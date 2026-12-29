"""Independently reproduce the native maps, replies and terminal result from the sealed trace."""
import hashlib
import json
import os
from pathlib import Path

import numpy as np
from pettingzoo import make
from pettingzoo.classic.chess import chess_utils

from chess_native_metrics import valid_action_id, valid_rewards, validate_outcome
from opponent_policy import choose, reply

PLAYERS = ("player_0", "player_1")


def legal_map(env):
    actor = env.agent_selection
    board = env.unwrapped.board
    return {str(index): chess_utils.action_to_move(board, int(index), int(actor == PLAYERS[1])).uci()
            for index in np.flatnonzero(env.observe(actor)["action_mask"])}


def validate_metrics(final, instance):
    validate_outcome(final, setup_plies=len(instance["opening_uci"]))
    trace = os.environ.get("CHESS_RESEARCH_VERIFY_TRACE")
    if not trace:
        raise ValueError("missing research Chess native trace")
    validate_trace(Path(trace).read_bytes(), final, instance)


def validate_trace(data, final, instance):
    metrics = final["metrics"]
    if hashlib.sha256(data).hexdigest() != metrics["trace_sha256"]:
        raise ValueError("research Chess trace digest mismatch")
    rows = [json.loads(line) for line in data.splitlines()]
    openings = instance["opening_uci"]
    if len(rows) != metrics["total_board_plies"] - len(openings) + metrics["native_illegal_actions"]:
        raise ValueError("research Chess trace length differs")
    env = make("aec", instance["env_id"])
    try:
        env.reset(seed=instance["seed"])
        board = env.unwrapped.board
        for uci in openings:
            env.step(int(reply(legal_map(env), uci)))
            if any(env.terminations.values()) or any(env.truncations.values()):
                raise ValueError("research Chess setup ended before a decision")
        for index, row in enumerate(rows):
            replay_turn(env, board, instance, row, index, metrics, len(rows))
        if board.fen() != metrics["final_fen"]:
            raise ValueError("research Chess final FEN differs")
        if (all(env.terminations.values()), all(env.truncations.values())) != (final["terminated"], final["truncated"]):
            raise ValueError("research Chess final native flags differ")
        outcome = board.outcome(claim_draw=True) if final["terminated"] and not final["truncated"] else None
        draw_reason = outcome.termination.name.lower() if outcome and outcome.winner is None else None
        if (outcome.result() if outcome else "*") != metrics["native_result"] or draw_reason != metrics["draw_reason"]:
            raise ValueError("research Chess final result differs")
    finally:
        env.close()


def replay_turn(env, board, instance, row, index, metrics, total):
    actor = PLAYERS[index % 2]
    if env.agent_selection != actor or any(env.terminations.values()) or any(env.truncations.values()):
        raise ValueError("invalid research Chess actor")
    legal = legal_map(env)
    action = row["action_id"]
    illegal = index == total - 1 and metrics["native_illegal_actions"] == 1
    if not valid_action_id(action):
        raise ValueError("invalid research Chess action ID")
    uci = legal.get(action)
    if (row["actor"] != actor or row["legal_moves"] != legal or type(row["decision"]) is not int
            or row["decision"] != index // 2 + 1 or row["fen_before"] != board.fen()
            or row["uci"] != uci or (uci is None) != illegal):
        raise ValueError("research Chess replay action map or decision differs")
    if actor == PLAYERS[1] and action != choose(instance, board, legal):
        raise ValueError("research Chess reply disagrees with the frozen opponent")
    env.step(int(action))
    if (row["fen_after"] != board.fen() or type(row["ply"]) is not int or row["ply"] != board.ply()
            or row["terminated"] is not all(env.terminations.values())
            or row["truncated"] is not all(env.truncations.values())
            or not valid_rewards(row["rewards"], [env.rewards[player] for player in PLAYERS])):
        raise ValueError("research Chess replay transition differs")
