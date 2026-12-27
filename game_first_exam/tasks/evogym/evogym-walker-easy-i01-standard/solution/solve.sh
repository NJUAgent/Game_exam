#!/bin/bash
set -euo pipefail
python3 - "$(dirname "$0")/actions.txt" <<'PYCODE'
from pathlib import Path
import sys

from game_client import GameClient

client = GameClient()
state = client.observe()
for action in Path(sys.argv[1]).read_text().splitlines():
    if state["done"]:
        break
    state = client.step(action, state["step"])
assert state["done"], "reference trajectory did not terminate"
print("Completed", state["step"], "steps")
PYCODE
