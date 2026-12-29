#!/bin/bash
set -euo pipefail
python3 - <<'PY'
from pathlib import Path

from game_client import GameClient

client = GameClient()
obs = client.observe()
for action in Path("/solution/actions.txt").read_text().splitlines():
    obs = client.step(action, expected_step=obs["step"])
    if obs["done"]:
        break
assert obs["done"] and obs["observation"]["solved"]
print("Fully separated in", obs["observation"]["moves"], "moves")
PY
