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
    )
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

        opponent = PolicyPlayer(
            **common,
            accept_open_team_sheet=True,
            open_timeout=None,
            deterministic=True,
        )
        checkpoint = os.path.join(_BENCH_DIR, "models", {
            "bc": "bc_100.zip", "sp": "sp2.zip", "bcsp": "bcsp2.zip",
            "sp16": "sp16.zip", "bcsp16": "bcsp16.zip",
        }[policy])
        opponent.policy = PPO.load(checkpoint, device=torch.device("cpu")).policy
        return opponent
    if policy == "llm":
        # Vendored vgc-bench LLMPlayer, swapped to a DeepSeek (OpenAI-compatible) API.
        # The API key must be present in the sim environment (OPENAI_API_KEY); the
        # sim container needs internet access to reach the endpoint.
        sys.path.insert(0, _BENCH_DIR)
        from vgc_bench.src.llm import LLMPlayer

        return LLMPlayer(
            "cpu",
            **common,
            accept_open_team_sheet=True,
            open_timeout=None,
        )
    raise ValueError(f"unknown opponent_policy: {policy}")


def initial_fingerprint(instance):
    """Bind the frozen matchup and series length before asynchronous team preview."""
    if instance['team_source'] == 'heldout':
        fields = ('team_source', 'team_pool_sha256', 'heldout_reg', 'num_heldout_teams')
    else:
        fields = ('team1', 'team2')
    keys = fields + ('opponent_policy', 'seed', 'games_per_episode')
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
            self._agent_team = instance["team1"]
            self._opp_team = instance["team2"]

        env = DoublesEnv(
            server_configuration=server,
            battle_format=instance["battle_format"],
            accept_open_team_sheet=True,
            team=self._agent_team,
            choose_on_teampreview=False,  # random auto team-preview; the agent only decides battle turns
            strict=False,  # an incompatible joint order falls back to a random legal order instead of faulting the episode
            open_timeout=None,          # the Showdown server warms up asynchronously; do not time out the websocket open
            challenge_timeout=600.0,    # generous battle-setup window: parallel sims contend for the loopback Showdown
            save_replays="/data/replays",  # poke-env writes a self-contained HTML replay when the battle ends
        )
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
        self._fingerprint = initial_fingerprint(instance)
        self._wait_for_battle()

    def _wait_for_battle(self, timeout: float = 60.0):
        # The random team preview (choose_on_teampreview=False) resolves on the
        # poke-env loop asynchronously; block until the battle is past the team
        # preview AND the first turn has started (active Pokemon on the field),
        # otherwise the agent's first move hits a half-constructed battle.
        import time
        deadline = time.time() + timeout
        while time.time() < deadline and (
            self.battle.teampreview or self.battle.active_pokemon is None
        ):
            time.sleep(0.2)

    def spec(self):
        return {
            "adapter_version": "1.0.0",
            "capabilities": Capabilities(images=False, action_mode="text", native_truncation=False).to_dict(),
            "action_schema": {"type": "string", "max_length": 4, "pattern": ACTION_PATTERN},
            "observation": "native VGC battle state serialized as JSON; see instruction.md",
            "opponent": self.instance["opponent_policy"],
            "format": self.instance["battle_format"],
        }

    # ------------------------------------------------------------- native action surface

    def _legal_actions(self):
        mask = self._DoublesEnv.get_action_mask_individual(self.battle, self._slot)
        return [i for i, v in enumerate(mask) if v]

    def _describe_action(self, index):
        try:
            order = self._DoublesEnv._action_to_order_individual(
                np.int64(index), self.battle, False, self._slot
            )
            return str(order)
        except ValueError:
            return f"action {index}"

    def observe(self):
        return {"step": self.steps, "done": self.ended, "observation": self._state()}

    def step(self, action):
        if self.ended:
            raise ValueError("episode closed")
        if not re.fullmatch(ACTION_PATTERN, action):
            raise ValueError("action must be a single action index")
        index = int(action)
        legal = self._legal_actions()
        if index not in legal:
            raise ValueError(f"illegal action index {index} for slot {self._slot}")
        self._pending.append(index)
        if len(self._pending) < 2:
            # first slot decided; ask for the second slot without advancing the game
            self._slot = 1
            return Transition(0.0, False, False)
        joint = np.array(self._pending, dtype=np.int64)
        self._pending = []
        self._slot = 0
        self.obs, reward, terminated, truncated, self.info = self.env.step(joint)
        self.steps += 1
        reward = float(reward) if reward is not None else 0.0
        self.return_ += reward
        if terminated:
            self._completed += 1
            self._wins += int(bool(self.battle.won))
            if self._game < self._games_per_episode:
                # The same agent code plays the next battle: auto-reset the native
                # game and continue the episode; only the last battle ends it.
                self._game += 1
                self.obs, self.info = self.env.reset(seed=self.instance["seed"] + self._game)
                self.battle = self.env.env.battle1
                self._wait_for_battle()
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
        }

    def fingerprint(self):
        return self._fingerprint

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

        lines = [f"VGC | {self.instance['battle_format']} | turn {state['turn']} | step {self.steps}"]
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

    def _pokemon(self, p):
        if p is None:
            return None
        return {
            "species": p.base_species,
            "hp_fraction": round(float(p.current_hp_fraction), 4),
            "status": p.status.name if p.status is not None else None,
            "ability": p.ability,
            "item": p.item,
            "moves": sorted(m.id for m in p.moves.values()),
            "types": sorted(t.name for t in p.types),
            "tera_type": p.tera_type.name if p.tera_type is not None else None,
            "fainted": bool(p.fainted),
        }

    def _team(self, team):
        states = [self._pokemon(p) for p in team.values() if p is not None]
        return sorted(states, key=lambda s: s["species"])

    def _battle_state(self):
        b = self.battle
        return {
            "turn": int(b.turn),
            "team": self._team(b.team),
            "opponent_team": self._team(b.opponent_team),
            "weather": sorted(w.name for w in b.weather),
            "fields": sorted(f.name for f in b.fields),
            "active": [self._pokemon(p) for p in b.active_pokemon],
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
        state["available_actions"] = [
            f"{i}: {self._describe_action(i)}" for i in self._legal_actions()
        ]
        return state
