#!/usr/bin/env python3
"""Public practice interface. All requested seeds are in the practice namespace."""
import argparse
from pathlib import Path
import subprocess
import sys

from baseline_protocol import PRACTICE_STOP, STYLES
KIT = Path("/app/kit")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("play", "batch", "fast", "vs"))
    parser.add_argument("left", help="C++ source, executable, or baseline")
    parser.add_argument("right", help="C++ source, executable, or baseline")
    parser.add_argument("--seed", type=int, default=8)
    parser.add_argument("--style", default="auto", choices=STYLES)
    parser.add_argument("--games", type=int, default=8)
    parser.add_argument("--out", default="latest")
    args = parser.parse_args()
    maps = 1 if args.command == "play" else (args.games + 1) // 2
    if not 1 <= args.games <= 512 or not 0 <= args.seed < PRACTICE_STOP or args.seed + maps > PRACTICE_STOP:
        parser.error("practice requires 1–512 games and every seed in [0, 2^32)")
    if not args.out.isascii() or not args.out.replace("-", "").replace("_", "").isalnum():
        parser.error("--out must be a simple replay name")

    def participant(value):
        if value == "baseline":
            return None
        path = Path(value).resolve()
        if not path.is_file():
            parser.error(f"expected a bot file: {value}")
        return str(path)

    left, right = participant(args.left), participant(args.right)
    if left is None or right is None:
        if args.command not in ("play", "batch", "vs"):
            parser.error("the isolated baseline supports play, batch and vs")
        from baseline_client import run
        try:
            return run(args, left, right)
        except (OSError, ValueError) as error:
            parser.exit(1, f"practice failed: {error}\n")

    command = [sys.executable, str(KIT / "arena.py"), args.command,
               left, right, "--seed", str(args.seed),
               "--style", args.style]
    if args.command == "play":
        command += ["--out", args.out]
    else:
        command += ["--games", str(args.games), "--workers", "1"]
    return subprocess.call(command, cwd=KIT)


if __name__ == "__main__":
    sys.exit(main())
