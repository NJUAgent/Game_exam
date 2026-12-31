#!/bin/bash
set -euo pipefail
cat > /app/output/gen.py <<'PY'
import json
from pathlib import Path

from game_client import GameClient

game = GameClient()
snapshot = game.observe()
actions = json.loads(Path("/solution/actions.json").read_text())
for action in actions:
    if snapshot["done"]:
        break
    snapshot = game.step(action, expected_step=snapshot["step"])
assert snapshot["done"] and snapshot["step"] == len(actions), "trajectory diverged"
assert snapshot["observation"]["outcome"] == "exited"
print("Completed", snapshot["step"], "steps")
PY
python3 /app/output/gen.py
