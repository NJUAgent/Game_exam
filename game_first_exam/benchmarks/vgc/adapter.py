"""Thin VGC adapter: one or more battles against a fixed native opponent.

The native battle engine (poke-env fork + Pokemon Showdown) is kept unmodified. The
opponent is fixed at construction so the two-player game becomes a single-agent
episode: the agent submits one native action index at a time (one per active slot,
two per turn) and the adapter applies the opponent's reply in the same native turn.

The agent sees only the serialized observation returned by `observe()`; the native
battle object and the Showdown websocket stay inside the trusted sim.
"""
import importlib.metadata
import os
import re
import sys
import textwrap

import numpy as np
from PIL import Image, ImageDraw

from contracts import Capabilities, Transition
from encoding import state_hash

# One action per decision point: a single native action index (0-based) for the
# slot named in the observation (`slot`: 0 or 1). A full turn is two submissions.
ACTION_PATTERN = r"^\d{1,3}$"


_BENCH_DIR = os.path.dirname(os.path.abspath(__file__))


def _make_opponent(policy, *, battle_format, team, server_configuration):
    from poke_env.player import MaxBasePowerPlayer, RandomPlayer, SimpleHeuristicsPlayer

    common = dict(
        battle_format=battle_format,
        team=team,
        server_configuration=server_configuration,
        open_timeout=60.0,  # loopback can accept TCP before Showdown finishes websocket warm-up
    )
    if policy == "llm":
        from vgc_bench.src.llm import LLMPlayer
        return LLMPlayer(**common)
    if policy == "random":
        return RandomPlayer(**common)
    if policy == "max_base_power":
        return MaxBasePowerPlayer(**common)
    if policy == "simple_heuristics":
        return SimpleHeuristicsPlayer(**common)
    if policy in ("bc", "sp", "bcsp", "sp16", "bcsp16"):
        # Vendored vgc-bench policy code + checkpoint (see vgc_bench/ and models/).
        # bc = behavior cloning; sp = pure self-play; bcsp = self-play initialized
        # with the BC checkpoint; sp16/bcsp16 = the 16-team variants. Each loads
        # its own PPO checkpoint from models/.
        sys.path.insert(0, _BENCH_DIR)
        import torch
        from stable_baselines3 import PPO

        from vgc_bench.src.policy_player import PolicyPlayer

        class CheckedPolicyPlayer(PolicyPlayer):
            def choose_move(self, battle):
                # The fork can emit move indices for an empty forced-switch
                # slot. Keep the checkpoint and restrict its input mask to
                # orders that the native converter can actually submit.
                from poke_env.environment import DoublesEnv
                from poke_env.player.battle_order import DefaultBattleOrder

                if battle.wait:
                    return DefaultBattleOrder()
                mask = np.array(DoublesEnv.get_action_mask(battle)).reshape(2, -1)
                for slot in (0, 1):
                    for idx in np.flatnonzero(mask[slot]):
                        try:
                            DoublesEnv._action_to_order_individual(idx, battle, False, slot)
                        except ValueError:
                            mask[slot, idx] = 0
                if not mask.any(axis=1).all():
                    raise ValueError("no convertible native policy action")
                inputs = {"observation": self.embed_battle(battle, fake_rating=2000),
                          "action_mask": mask.flatten()}
                with torch.no_grad():
                    obs = {k: torch.as_tensor(v, device=self.policy.device).unsqueeze(0)
                           for k, v in inputs.items()}
                    action, _, _ = self.policy.forward(obs, deterministic=self.deterministic)
                return DoublesEnv.action_to_order(action.cpu().numpy()[0], battle, strict=True)

        opponent = CheckedPolicyPlayer(
            **common,
            accept_open_team_sheet=True,
            deterministic=True,
        )
        checkpoint = os.path.join(_BENCH_DIR, "models", {
            "bc": "bc_100.zip", "sp": "sp2.zip", "bcsp": "bcsp2.zip",
            "sp16": "sp16.zip", "bcsp16": "bcsp16.zip",
        }[policy])
        opponent.policy = PPO.load(checkpoint, device=torch.device("cpu")).policy
        return opponent
    raise ValueError(f"unknown opponent_policy: {policy}")


def initial_fingerprint(instance):
    """Bind the frozen matchup and series length before asynchronous team preview."""
    if instance['team_source'] == 'heldout':
        fields = ('team_source', 'team_pool_sha256', 'heldout_reg', 'num_heldout_teams')
    else:
        fields = ('team1', 'team2')
    keys = fields + ('observation_profile', 'battle_format', 'opponent_policy', 'seed', 'games_per_episode')
    return state_hash({key: instance[key] for key in keys})


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for name, version in instance["engine_versions"].items():
            if importlib.metadata.version(name) != version:
                raise ValueError(f"engine version mismatch: {name}")

        from gymnasium.spaces import Box
        from poke_env.environment import DoublesEnv, SingleAgentWrapper
        from poke_env.ps_client import ServerConfiguration

        # Showdown runs in the same container on loopback; the agent cannot reach it.
        server = ServerConfiguration(
            "ws://127.0.0.1:7200/showdown/websocket",
            "https://play.pokemonshowdown.com/action.php?",
        )
        # Team source: the fixed instance teams, or (heldout) the 72 out-of-
        # distribution teams drawn from the vendored vgc-bench pool by the seed.
        if instance.get("team_source") == "heldout":
            import random
            random.seed(instance["seed"])
            from vgc_bench.src.teams import RandomTeamBuilder
            self._agent_team = RandomTeamBuilder(
                instance["seed"], instance["num_heldout_teams"], instance["heldout_reg"],
                take_from_end=True,
            )
            self._opp_team = RandomTeamBuilder(
                instance["seed"], instance["num_heldout_teams"], instance["heldout_reg"],
                take_from_end=True,
            )
        else:
            # The fork prepopulates previews for ConstantTeambuilder with
            # empty details. On open sheets Rotom-Heat and Tauros-Paldea-Aqua
            # can then be registered twice. Send the same packed bytes via
            # the regular builder path so Showdown supplies the form details.
            from poke_env.teambuilder import ConstantTeambuilder, Teambuilder

            class FixedTeam(Teambuilder):
                def __init__(self, text):
                    self.packed = ConstantTeambuilder(text).yield_team()

                def yield_team(self):
                    return self.packed

            self._agent_team = FixedTeam(instance["team1"])
            self._opp_team = FixedTeam(instance["team2"])

        env = DoublesEnv(
            server_configuration=server,
            battle_format=instance["battle_format"],
            accept_open_team_sheet=True,
            team=self._agent_team,
            choose_on_teampreview=True,
            strict=True,
            open_timeout=None,          # the Showdown server warms up asynchronously; do not time out the websocket open
            challenge_timeout=600.0,    # generous battle-setup window: parallel sims contend for the loopback Showdown
            save_replays="/data/replays",  # poke-env writes a self-contained HTML replay when the battle ends
        )
        # SingleAgentWrapper uses the opponent for decisions only. Both
        # Showdown clients otherwise receive the first builder from DoublesEnv.
        env.agent2.update_team(self._opp_team)
        opponent = _make_opponent(
            instance["opponent_policy"],
            battle_format=instance["battle_format"],
            team=self._opp_team,
            server_configuration=server,
        )
        # poke-env's SingleAgentWrapper reads the PettingZoo-style dict that
        # vgc-bench's ShowdownEnv adds on top of DoublesEnv; supply a real Box
        # space for each agent (the adapter serves its own JSON observation).
        env.observation_spaces = {
            agent: Box(0, 1, shape=(1,), dtype=np.float32)
            for agent in env.possible_agents
        }
        self.env = SingleAgentWrapper(env, opponent)
        self.obs, self.info = self.env.reset(seed=instance["seed"])
        self.battle = self.env.env.battle1
        self._DoublesEnv = DoublesEnv
        self._slot = 0        # which active slot is being decided (0 or 1)
        self._pending = []    # actions already chosen for this turn
        self.return_ = 0.0
        self.steps = 0
        self.ended = False
        # Multi-game episodes (write once, play many): the same agent code plays
        # `games_per_episode` battles; each finished battle is auto-reset and the
        # episode ends only after the last one. The win metric becomes the win rate.
        self._games_per_episode = instance.get("games_per_episode", 1)
        self._game = 1
        self._wins = 0
        self._completed = 0
        self._results = []
        self._fingerprint = initial_fingerprint(instance)
        self._start_preview()

    def _start_preview(self):
        # reset() blocks on both native decision queues. Polling for turn 1
        # here would deadlock: both pairs must be submitted by the player.
        self._draft = []
        for side in (self.battle, self.env.env.battle2):
            if (not side.teampreview or len(side.team) != 6
                    or len({p.base_species for p in side.team.values()}) != 6):
                raise ValueError("expected a six-member VGC team preview")
        if not self._legal_actions():
            raise ValueError("no compatible VGC leads")

    def spec(self):
        return {
            "adapter_version": "1.0.0",
            "capabilities": Capabilities(images=False, action_mode="text", native_truncation=True).to_dict(),
            "action_schema": {"type": "string", "max_length": 4, "pattern": ACTION_PATTERN},
            "observation": "native VGC battle state serialized as JSON; see instruction.md",
            "opponent": self.instance["opponent_policy"],
            "format": self.instance["battle_format"],
        }

    # ------------------------------------------------------------- native action surface

    def _joint(self, first, second):
        # Let the pinned doubles engine decide compatibility, including forced
        # switches and once-per-team mechanics. Never request a random fallback.
        joint = np.array([first, second], dtype=np.int64)
        # The native wrapper consumes a decision from P2 alone on forced
        # replacements. In that case P1 has two placeholder passes and
        # DoublesEnv.step skips P1 order conversion altogether.
        if not self.env.env.agent1_to_move:
            if first or second:
                raise ValueError("only pass is allowed while waiting")
            return joint
        if self.battle.teampreview:
            picks = self._draft + [first, second]
            if (len(picks) > 4 or len(set(picks)) != len(picks)
                    or not all(1 <= i <= len(self.battle.team) for i in picks)):
                raise ValueError("invalid team preview pair")
        self._DoublesEnv.action_to_order(joint, self.battle, strict=True)
        return joint

    def _compatible(self, first, second):
        try:
            self._joint(first, second)
        except ValueError:
            return False
        return True

    def _legal_actions(self):
        if self.ended:
            return []
        if not self.env.env.agent1_to_move:
            return [0]
        masks = [self._DoublesEnv.get_action_mask_individual(self.battle, i) for i in (0, 1)]
        seconds = [i for i, enabled in enumerate(masks[1]) if enabled]
        if self._slot == 1:
            return [j for j in seconds if self._compatible(self._pending[0], j)]
        return [i for i, enabled in enumerate(masks[0])
                if enabled and any(self._compatible(i, j) for j in seconds)]

    def _describe_action(self, index):
        if self.battle.teampreview:
            return "select " + list(self.battle.team.values())[index - 1].base_species
        if not self.env.env.agent1_to_move:
            return "pass (opponent decision)"
        try:
            order = self._DoublesEnv._action_to_order_individual(
                np.int64(index), self.battle, False, self._slot
            )
            return str(order)
        except ValueError:
            return f"action {index}"

    def observe(self):
        return {"step": self.steps, "done": self.ended, "observation": self._state()}

    def is_legal_action(self, action):
        return bool(re.fullmatch(ACTION_PATTERN, action)) and int(action) in self._legal_actions()

    def step(self, action):
        if self.ended:
            raise ValueError("episode closed")
        if not re.fullmatch(ACTION_PATTERN, action):
            raise ValueError("action must be a single action index")
        index = int(action)
        legal = self._legal_actions()
        if index not in legal:
            raise ValueError(f"illegal action index {index} for slot {self._slot}")
        if self._slot == 0:
            self._pending = [index]
            # first slot decided; ask for the second slot without advancing the game
            self._slot = 1
            return Transition(0.0, False, False)
        joint = self._joint(self._pending[0], index)
        preview = self.battle.teampreview
        self.obs, reward, terminated, truncated, self.info = self.env.step(joint)
        if preview:
            self._draft.extend(joint.tolist())
            if self.battle.teampreview != (len(self._draft) == 2):
                raise ValueError("native preview out of sync")
        self._pending = []
        self._slot = 0
        self.steps += 1
        reward = float(reward) if reward is not None else 0.0
        self.return_ += reward
        if terminated or truncated:
            outcome = 'win' if self.battle.won else 'loss' if self.battle.lost else 'draw'
            self._results.append({'end_step': self.steps, 'outcome': outcome,
                                  'truncated': bool(truncated), 'team_order': list(self._draft)})
            self._completed += 1
            self._wins += int(outcome == 'win')
            if self._game < self._games_per_episode:
                # The same agent code plays the next battle: auto-reset the native
                # game and continue the episode; only the last battle ends it.
                self._game += 1
                self.obs, self.info = self.env.reset(seed=self.instance["seed"] + self._game)
                self.battle = self.env.env.battle1
                self._start_preview()
                return Transition(reward, False, False)
        self.ended = bool(terminated or truncated)
        return Transition(reward, bool(terminated), bool(truncated))

    def success(self):
        rate = self._wins / self._games_per_episode
        return bool(rate >= 0.5)

    def metrics(self):
        # Called from finalize(), before Harbor collects artifacts, so the replay
        # log is captured even though close() runs after the SIGTERM collection.
        self._write_replay_log()
        rate = self._wins / self._games_per_episode
        return {
            "win": rate,
            "completion_score": 100 * rate,
            "native_return": self.return_,
            "native_steps": self.steps,
            "wins": self._wins,
            "games_played": self._completed,
            "battle_results": list(self._results),
        }

    def fingerprint(self):
        if self.steps == 0 and not self._pending:
            return self._fingerprint
        return state_hash({"matchup": self._fingerprint, "decision": self.steps,
                           "slot": self._slot, "pending": self._pending, "game": self._game,
                           "wins": self._wins, "state": self._battle_state()})

    def frame(self):
        """Audit-video transcript of the battle state; not an added observation."""
        state = self._state()

        def pkmn(p):
            if p is None:
                return "?"
            hp = f"{p['hp_fraction'] * 100:.0f}%" if p.get("hp_fraction") is not None else "?%"
            status = f" [{p['status']}]" if p.get("status") else ""
            item = p.get("item") or "no item"
            moves = "/".join(p.get("moves") or []) or "no moves"
            return f"{p['species']} {hp}{status} | {item} | {moves}"

        lines = [f"VGC | {self.instance['battle_format']} | {state['phase']} {state['team_order']} | turn {state['turn']} | step {self.steps}"]
        if state.get("won") is True:
            lines.append("RESULT: WON")
        elif state.get("lost") is True:
            lines.append("RESULT: LOST")
        if state.get("weather"):
            lines.append("Weather: " + ", ".join(state["weather"]))
        if state.get("fields"):
            lines.append("Fields: " + ", ".join(state["fields"]))
        lines += ["", "== YOUR ACTIVE =="] + [pkmn(p) for p in state["active"]]
        lines += ["", "== OPPONENT ACTIVE =="] + [pkmn(p) for p in state["opponent_active"]]
        lines += ["", "== YOUR TEAM =="] + [pkmn(p) for p in state["team"]]
        lines += ["", "== OPPONENT TEAM =="] + [pkmn(p) for p in state["opponent_team"]]

        text = re.sub(r"[^\x20-\x7e\n]", "?", "\n".join(lines))
        canvas = Image.new("RGB", (960, 640), (245, 246, 248))
        draw = ImageDraw.Draw(canvas)
        wrapped = []
        for line in text.splitlines():
            wrapped.extend(textwrap.wrap(line, width=130) or [""])
        draw.multiline_text((20, 18), "\n".join(wrapped[:46]), fill=(20, 25, 35), spacing=3)
        return np.asarray(canvas)

    def close(self):
        self._write_replay_log()
        self.env.close()

    def _write_replay_log(self):
        # Best-effort evidence: the raw Showdown protocol log, which the official
        # replay viewer renders as an interactive HTML battle page.
        try:
            from pathlib import Path
            Path("/data").mkdir(parents=True, exist_ok=True)
            Path("/data/replay.log").write_text(self.battle._build_replay_log() + "\n")
        except Exception:
            pass

    # ------------------------------------------------------------------ serialization

    @staticmethod
    def _counters(mapping):
        return {key.name: int(count) for key, count in mapping.items()}

    def _pokemon(self, p, *, own=False):
        if p is None:
            return None
        state = {
            "species": p.species,
            "base_species": p.base_species,
            "boosts": dict(p.boosts),
            "effects": self._counters(p.effects),
            "status_counter": p.status_counter,
            "revealed": bool(p.revealed),
            "terastallized": bool(p.is_terastallized),
            "hp_fraction": round(float(p.current_hp_fraction), 4),
            "status": p.status.name if p.status is not None else None,
            "ability": p.ability,
            "item": p.item,
            "moves": sorted(m.id for m in p.moves.values()),
            "types": sorted(t.name for t in p.types),
            "tera_type": p.tera_type.name if p.tera_type is not None else None,
            "fainted": bool(p.fainted),
        }
        if own:
            state.update(
                stats=dict(p.stats),
                hp=p.current_hp, max_hp=p.max_hp,
                pp={m.id: [m.current_pp, m.max_pp] for m in p.moves.values()},
            )
        return state

    def _phase(self):
        if self.ended:
            return "finished"
        if self.battle.teampreview:
            return "select_reserves" if self._draft else "select_leads"
        if not self.env.env.agent1_to_move:
            return "wait"
        return "replacement" if any(self.battle.force_switch) else "battle"

    def _battle_state(self):
        # Only read the player-side battle. Never serialize the opponent's
        # private selection flags, PP, stats or native team ordering.
        b = self.battle
        return {
            "turn": int(b.turn),
            "phase": self._phase(),
            "team_order": list(self._draft),
            "team": [dict(self._pokemon(p, own=True), team_index=i)
                     for i, p in enumerate(b.team.values(), 1)],
            "opponent_team": sorted((self._pokemon(p) for p in b.opponent_team.values()),
                                    key=lambda p: p["species"]),
            "weather": sorted(w.name for w in b.weather),
            "fields": sorted(f.name for f in b.fields),
            "weather_start": self._counters(b.weather),
            "field_start": self._counters(b.fields),
            "side_conditions": self._counters(b.side_conditions),
            "opponent_side_conditions": self._counters(b.opponent_side_conditions),
            "force_switch": list(b.force_switch),
            "trapped": list(b.trapped),
            "can_mega_evolve": list(b.can_mega_evolve),
            "can_tera": list(b.can_tera),
            "active": [self._pokemon(p, own=True) for p in b.active_pokemon],
            "opponent_active": [self._pokemon(p) for p in b.opponent_active_pokemon],
        }

    def _state(self):
        """Player-visible battle state plus the numbered legal actions for the
        current decision slot."""
        b = self.battle
        state = self._battle_state()
        state["won"] = b.won
        state["lost"] = b.lost
        state["slot"] = self._slot
        state["pending"] = self._pending[0] if self._pending else None
        state["game"] = self._game
        state["games_played"] = self._completed
        state["wins"] = self._wins
        state["available_actions"] = [
            f"{i}: {self._describe_action(i)}" for i in self._legal_actions()
        ]
        return state
