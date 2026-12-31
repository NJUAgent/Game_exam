"""Offline contract check with the pinned poke-env, no websocket or model calls."""
import asyncio
import json
import logging
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / p) for p in ("game_first_exam/runtime", "game_first_exam/benchmarks/vgc",
                                        "shared/opponent")]
from adapter import Adapter
from poke_env.battle import DoubleBattle, Weather, Field, SideCondition, Effect
from poke_env.environment import DoublesEnv, SingleAgentWrapper
from poke_env.environment.env import _EnvPlayer
from vgc_bench.src.llm import LLMPlayer


def preview():
    battle = DoubleBattle("battle-test", "tester", logging.getLogger(), gen=9)
    battle.parse_message(["", "tier", "gen9championsvgc2026regma"])
    names = ["Pikachu", "Raichu", "Pichu", "Jolteon", "Zapdos", "Electabuzz"]
    team = [dict(ident="p1: " + name, details=name, active=False, condition="100/100",
                 item="", moves=["thunderbolt"], ability="static", baseAbility="static",
                 stats=dict.fromkeys(["atk", "def", "spa", "spd", "spe"], 100)) for name in names]
    battle.parse_request(dict(teamPreview=True, maxTeamSize=4, side=dict(id="p1", pokemon=team)))
    for name in reversed(names):
        battle.parse_message(["", "poke", "p2", name, ""])
    return battle


def check():
    b, opponent_view = preview(), preview()
    opponent = LLMPlayer.__new__(LLMPlayer)
    opponent._teampreview_drafts = {}
    opponent.get_response = Mock(return_value="1")
    wrapped = SingleAgentWrapper.__new__(SingleAgentWrapper)
    wrapped.second_teampreview_action = None
    wrapped.opponent = opponent
    orders = []

    def submit(actions):
        for side, battle in (("p1", b), ("p2", opponent_view)):
            DoublesEnv.action_to_order(actions[side], battle, strict=True)
            for i in actions[side]:
                list(battle.team.values())[i - 1]._selected_in_teampreview = True
        orders.append(actions["p2"].tolist())
        if len(orders) == 2:
            b._teampreview = opponent_view._teampreview = False
        return tuple({"p1": value} for value in ({}, None, False, False, {}))

    wrapped.env = SimpleNamespace(agent1_to_move=True, step=submit, battle2=opponent_view,
                                  agent1=SimpleNamespace(username="p1"), agent2=SimpleNamespace(username="p2"))
    a = Adapter.__new__(Adapter)
    a.env, a.battle, a._DoublesEnv = wrapped, b, DoublesEnv
    a._pending, a.ended, a._game, a.return_ = [], False, 1, 0
    a._completed = a._wins = a.steps = a._slot = 0
    a.instance = {"battle_format": b.format}
    a._start_preview()
    for n, pick in enumerate((6, 2, 4, 1)):
        obs = a.observe()["observation"]
        json.dumps(obs, allow_nan=False)
        assert obs["phase"] == ("select_leads" if n < 2 else "select_reserves")
        legal = [int(x.split(":")[0]) for x in obs["available_actions"]]
        assert len(legal) == 6 - n and pick in legal
        assert len(obs["opponent_team"]) == 6
        assert not any({"stats", "hp", "pp", "team_index", "selected_in_teampreview"} & m.keys()
                       for m in obs["opponent_team"])
        assert obs["team"][pick-1]["team_index"] == pick and a.frame().size
        if n:
            try:
                a.step("6")
                raise AssertionError("reused a team member")
            except ValueError:
                assert a.observe()["observation"] == obs
        a.step(str(pick))
    assert orders == [[1, 2], [3, 4]] and opponent.get_response.call_count == 4
    assert a.steps == 2 and a._draft == [6, 2, 4, 1]

    # Independently send the adapter's choices through the fork's asynchronous
    # native team builder, replacing only the socket-backed decision queue.
    import numpy as np
    reference = preview()
    pairs = iter(np.array(a._draft).reshape(2, 2))

    async def choose(battle):
        return DoublesEnv.action_to_order(next(pairs), battle, strict=True)

    player = SimpleNamespace(_choose_on_teampreview=True, _choose_move=choose)
    assert asyncio.run(_EnvPlayer._teampreview(player, reference)) == "/team 6241"
    assert [p.selected_in_teampreview for p in reference.team.values()] == [
        p.selected_in_teampreview for p in b.team.values()
    ]
    b.weather[Weather.RAINDANCE] = 2
    b.fields[Field.TRICK_ROOM] = 3
    b.side_conditions[SideCondition.SPIKES] = 2
    b.opponent_side_conditions[SideCondition.TAILWIND] = 3
    mon = next(iter(b.team.values()))
    mon.boosts["atk"] = -1
    mon.effects[Effect.CONFUSION] = 1
    move = mon.moves["thunderbolt"]
    move.use()
    state = a._battle_state()
    assert state["phase"] == "battle" and state["weather_start"]["RAINDANCE"] == 2
    assert state["field_start"]["TRICK_ROOM"] == 3 and state["side_conditions"]["SPIKES"] == 2
    assert state["opponent_side_conditions"]["TAILWIND"] == 3
    first = state["team"][0]
    assert first["boosts"]["atk"] == -1 and first["effects"]["CONFUSION"] == 1
    assert first["pp"][move.id] == [move.max_pp - 1, move.max_pp]
    # Two simultaneous replacements with exactly two reserves available.
    b._force_switch = [True, True]
    subs = [list(b.team.values())[i - 1] for i in a._draft[2:]]
    b._available_switches = [list(subs), list(subs)]
    assert a._phase() == "replacement" and a._legal_actions() == [1, 4]
    a.step("4")
    assert a._legal_actions() == [1]
    try:
        a.step("4")
        raise AssertionError("duplicate reserve was accepted")
    except ValueError:
        assert a._pending == [4] and a.steps == 2 and len(orders) == 2
    assert a._joint(4, 1).tolist() == [4, 1]
    print("Native VGC preview, strict pairs, simulated LLM draft and player view passed")


if __name__ == "__main__":
    check()
