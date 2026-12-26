"""Confirm an unprivileged driver can start inside this image before loading any entrant."""

import os
import sys
from pathlib import Path

from arena_core import Arena, Pilot


def probe():
    with_driver = {
        "manifest.json": {"version": 1, "mode": "driver"},
        "driver.js": "function act(s){return s.tick === 0 ? 1 : 0}",
    }
    driver = Pilot(with_driver)
    try:
        if driver.exchange(b"0\n") != b"1\n":
            raise RuntimeError("sandbox did not answer a calibration request")
    finally:
        driver.close()


def check_grid(roster):
    """Check the frozen engine and GPU on a fresh grid without executing a submission."""
    from match import load_roster

    entry, _ = load_roster(roster)
    rows = entry["entries"]
    arena = Arena(entry["family"], entry["mode"], names=[r["label"] for r in rows])
    try:
        if any(r.get("renderer") not in (None, arena.renderer) for r in rows):
            raise RuntimeError("practice and race renderers differ")
    finally:
        arena.close()


if __name__ == "__main__":
    if sys.argv[1:] == ["probe"]:
        probe()
    elif len(sys.argv) == 3 and sys.argv[1] == "check-grid":
        probe()
        check_grid(Path(sys.argv[2]))
    elif len(sys.argv) == 4 and sys.argv[1] in ("race", "verify"):
        if sys.argv[1] == "race":
            probe()
        os.execv(sys.executable, [sys.executable, str(Path(__file__).with_name("match.py")), *sys.argv[1:]])
    else:
        raise SystemExit("expected probe, check-grid ROSTER or race|verify ROSTER DIRECTORY")
