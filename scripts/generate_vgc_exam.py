#!/usr/bin/env python3
"""Generate the VGC exam's frozen (team1, team2) pairings from the 64-team pool.

The pool is game_first_exam/benchmarks/vgc/teams/reg_ma/*.txt (the 64 "unseen"
teams, selected exactly as vgc-bench's RandomTeamBuilder does for the generalization
test). Both sides of a battle draw independently from the pool (mirror matches
allowed), matching VGC-Bench's RandomTeamBuilder.yield_team (random.choice), but
seeded here so the pairing is reproducible.

Usage:
    python scripts/generate_vgc_exam.py <num_pairs> [seed]   # -> vgc_exam_pairs.json
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEAMS_DIR = ROOT / "game_first_exam/benchmarks/vgc/teams/reg_ma"


def pool() -> list[str]:
    """Sorted team file names, mirroring RandomTeamBuilder.get_team_paths(reg)."""
    return sorted(p.stem for p in TEAMS_DIR.glob("*.txt"))


def main(argv: list[str]) -> int:
    if not argv or not argv[0].isdigit():
        print(__doc__)
        return 2
    num_pairs = int(argv[0])
    seed = int(argv[1]) if len(argv) > 1 else 0
    names = pool()
    if len(names) < 2:
        raise SystemExit(f"need at least 2 teams; found {len(names)}")
    rng = random.Random(seed)
    pairs = [{"team1": rng.choice(names), "team2": rng.choice(names)} for _ in range(num_pairs)]
    out = ROOT / "vgc_exam_pairs.json"
    out.write_text(json.dumps({"seed": seed, "pool_size": len(names), "pairs": pairs}, indent=2) + "\n",
                   encoding="utf-8")
    print(f"wrote {num_pairs} pairs (seed {seed}, pool {len(names)}) to {out.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
