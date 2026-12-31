#!/usr/bin/env python3
"""Sample names from the same 72-team held-out pool as VGC-Bench.

Use the run seed to shuffle sorted regulation MA paths and take the last
72 entries, as RandomTeamBuilder does. These are illustrative independent
draws. Live team choices also depend on the engine's random calls.

Usage: python scripts/generate_vgc_exam.py <num_pairs> [seed]
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEAMS_DIR = ROOT / "game_first_exam/benchmarks/vgc/teams/reg_ma"


def pool(seed: int = 0) -> list[str]:
    paths = sorted(TEAMS_DIR.rglob("*.txt"))
    if len(paths) < 72:
        raise ValueError("held-out regulation MA requires at least 72 team files")
    random.Random(seed).shuffle(paths)
    return [p.relative_to(TEAMS_DIR).with_suffix("").as_posix() for p in paths[-72:]]


def main(argv: list[str]) -> int:
    if not argv or not argv[0].isdigit():
        print(__doc__)
        return 2
    num_pairs = int(argv[0])
    seed = int(argv[1]) if len(argv) > 1 else 0
    names = pool(seed)
    rng = random.Random(seed)
    pairs = [{"team1": rng.choice(names), "team2": rng.choice(names)} for _ in range(num_pairs)]
    out = ROOT / "vgc_exam_pairs.json"
    out.write_text(json.dumps({"seed": seed, "pool_size": len(names), "pairs": pairs}, indent=2) + "\n",
                   encoding="utf-8")
    print(f"wrote {num_pairs} pairs (seed {seed}, pool {len(names)}) to {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
