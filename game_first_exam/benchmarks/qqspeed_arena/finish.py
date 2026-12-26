"""One development session per agent, one frozen roster, four distinct starts."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

from arena_core import HERE, SINGLE
from collect import collect
from match import tables, verify
from rotation import ROUNDS, prepare_rounds, check_rounds, verify_series
from series_report import publish
from viewer import export


def run_series(root):
    roster, rounds = root / "roster", root / "rounds"
    if any((root / name).exists() for name in ("roster", "rounds", "view", "match")):
        raise FileExistsError("Existing meet. Use --render-only for a completed series.")
    collect(root / "plan", root / "jobs", roster)
    prepare_rounds(roster, rounds)
    run_remaining(root)


def run_remaining(root):
    """Skip only a verified prefix. A consumed, incomplete start blocks the series."""
    roster, rounds = root / "roster", root / "rounds"
    check_rounds(roster, rounds)
    pending = []
    for n in range(1, ROUNDS + 1):
        folder = rounds / str(n)
        dest = folder / "match"
        if (folder / "roster/official-started").is_dir():
            if pending or not (dest / "started").is_file():
                raise ValueError("missing or out-of-order official start")
            verify(dest, folder / "roster", native=True)
        elif dest.exists() and any(dest.iterdir()):
            raise ValueError("unregistered race data")
        else:
            pending.append(n)
    for n in pending:
        check_rounds(roster, rounds)
        folder = rounds / str(n)
        subprocess.run(
            ["bash", str(HERE / "final.sh"), "race", str(folder / "roster"), str(folder / "match")],
            check=True,
        )


def finish(root, render_only=False, continue_series=False):
    root = root.resolve()
    if continue_series:
        run_remaining(root)
    elif not render_only:
        run_series(root)
    rounds = root / "rounds"
    series = verify_series(root / "roster", rounds)
    view = root / "view"
    for n in range(1, ROUNDS + 1):
        folder = rounds / str(n)
        dest = view / f"round-{n}"
        dest.mkdir(exist_ok=True, parents=True)
        for name in ("final.json", "road.json", "roster.json", "events.json", "race.jsonl.gz"):
            shutil.copyfile(folder / "match" / name, dest / name)
        result = verify(dest, folder / "roster")
        tables(dest, result)
        export(dest)
        subprocess.run(
            [sys.executable, str(SINGLE / "replay.py"), str(dest), "--video", "--gpu", "--fps", "30"],
            check=True,
        )
    publish(view, series)
    print(view / "index.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Private meet containing plan/ and jobs/")
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--continue-series", action="store_true", help="After a failed preflight, run only unstarted rounds"
    )
    action.add_argument(
        "--render-only", action="store_true", help="Verify and render four completed rounds"
    )
    args = parser.parse_args()
    finish(args.root, args.render_only, args.continue_series)
