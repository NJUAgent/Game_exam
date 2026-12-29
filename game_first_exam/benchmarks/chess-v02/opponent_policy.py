"""Dispatch existing H and S unchanged, with the frozen trusted S2-512 opponent."""
import json
import os
from pathlib import Path

from base_opponent_policy import choose as choose_base, reply

STOCKFISH_512 = "stockfish-17.1-avx2-n512"


def choose(instance, board, legal):
    if instance["opponent_policy"] != STOCKFISH_512:
        return choose_base(instance, board, legal)
    from stockfish_policy import trusted_engine
    result = trusted_engine().play(board, 512)
    if path := os.environ.get("CHESS_STOCKFISH_TRACE"):
        with Path(path).open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(result, separators=(",", ":")) + "\n")
    return reply(legal, result["uci"])
