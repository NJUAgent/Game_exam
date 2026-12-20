"""Optional pairwise strength check on the four published openings."""
import json
import sys
from pathlib import Path

EXAM = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(EXAM / "benchmarks/halite"), str(EXAM / "runtime")]

from adapter import Adapter
from instance_schema import MAPS, SEED, TIERS
from opponents import bot


def compare(player):
    game = Adapter({"seed": SEED})
    while not game.finished():
        game.step(json.dumps(bot(game.observe(), 0, player)))
    for opponent in TIERS:
        if opponent == player:
            continue
        fixtures = [m for m in game.matches if m["tier"] == opponent]
        margins = [m["banks"][0] - max(m["banks"][1:]) for m in fixtures]
        print(f"L{player} vs L{opponent}   {sum(d > 0 for d in margins)}/{len(MAPS)}")
        if len(fixtures) != len(MAPS) or any(d * (player - opponent) <= 0 for d in margins):
            raise ValueError("Check the difficulty ordering on the published boards")


if __name__ == "__main__":
    for tier in TIERS:
        compare(tier)
