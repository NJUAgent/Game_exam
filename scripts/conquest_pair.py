"""Run two independent Harbor development sessions and automatically play their frozen bots."""
import argparse
from pathlib import Path
import subprocess
import sys

from conquest_match import ROOT, run


def pair(directory, profiles, smoke=False):
    directory.mkdir(parents=True)
    suite = "conquest-smoke" if smoke else "conquest"
    trials = {}
    for seat, profile in zip(("A", "B"), profiles, strict=True):
        name = "conquest-agent-" + seat.lower()
        subprocess.run([sys.executable, str(ROOT / "scripts/efe.py"), "run", "--game-suite", suite,
                        "--standard", "--for-agent-type", "coding", "--game-agent-type", "coding",
                        "--game-network", "restricted", "-c", str(profile), "--plugin", "game_harbor:GameRecords",
                        "--jobs-dir", str(directory), "--job-name", name, "-y"], cwd=ROOT, check=True)
        records = list((directory / name).glob("*/verifier/event.json"))
        if len(records) != 1:
            raise ValueError(f"expected one sealed trial for {seat}, got {len(records)}")
        trials[seat] = records[0].parents[1]
    run(directory / "match", trials)
    print("Official report", directory / "match/report/report.json")
    replay = directory / "match/report/replay.html"
    if replay.is_file():
        print("Replay", replay)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory visible to Docker")
    parser.add_argument("profiles", type=Path, nargs=2, metavar=("PROFILE_A", "PROFILE_B"))
    parser.add_argument("--smoke", action="store_true", help="one seed and swapped seats")
    args = parser.parse_args()
    pair(args.directory.resolve(), [p.resolve(strict=True) for p in args.profiles], args.smoke)
