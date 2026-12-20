#!/bin/bash
set -euo pipefail
python3 - <<'PYCODE'
import json
from pathlib import Path
from game_client import GameClient

client = GameClient()
state = client.observe()
for action in json.loads(Path("/solution/actions.json").read_text()):
    if state["done"]:
        break
    state = client.step(action, expected_step=state["step"])
assert state["done"], "The reference trajectory did not finish"
PYCODE
