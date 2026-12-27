"""Compare actual keyboard and pointer commands to the installed game state API."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
EXAM = HERE.parents[2]
BENCH = EXAM / "benchmarks/curling"
sys.path.insert(0, str(BENCH))

from events import LIMITS, MEDALS, PAIRS


def main():
    root = Path(os.environ["RCB_CURLING_SRC"])
    expected = json.loads((BENCH / "upstream.json").read_text())
    for name, digest in expected.items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Upstream revision mismatch in {name}")
    shots = []
    for family, events in PAIRS.items():
        route = EXAM / "tasks/curling" / f"curling-{family}-i01-standard/solution/route.json"
        actions = json.loads(route.read_text())
        shots.append({"events": events, "actions": actions, "thresholds": [
            dict(zip(MEDALS, LIMITS[event])) for event in events
        ]})
    subprocess.run(["node", str(HERE / "compare_native.mjs")],
                   input=json.dumps(shots), text=True, check=True)


if __name__ == "__main__":
    main()
