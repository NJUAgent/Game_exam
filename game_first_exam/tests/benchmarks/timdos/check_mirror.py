"""Standalone regression checks. No game assets, Docker or model needed."""
from pathlib import Path
import sys

import numpy as np

root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(root / "runtime"), str(root / "benchmarks/timdos")]
from adapter import mirror_event, mirror_progress


def run(events):
    stage = 0
    for event in events:
        stage = mirror_progress(stage, event)
    return stage


def check():
    for value in (0, 128, 255):
        assert mirror_event(np.full((400, 640, 3), value, dtype=np.uint8)) is None
    first, room, both, last = "complete-1", "workshop-2", "both-balls", "complete-2"
    assert run([room, both, last, None]) == 0
    assert run([first, first, last, both]) == 1
    assert run([first, room, None, first]) == 2
    assert run([first, room, both, both, room]) == 3
    assert run([first, room, both, last]) == 4
    assert run([first, room, last]) == 4
    assert run([last, room, both, first]) == 1
    assert run([first, room, last, room, first, None]) == 4


if __name__ == "__main__":
    check()
    print("Mirror Images checkpoint ordering passed")
