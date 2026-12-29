#!/bin/bash
set -euo pipefail
python3 - <<'PYCODE'
import json
from game_client import GameClient

client = GameClient()
target = client.spec()["target"]
obs = client.observe()
with open("/solution/actions.json") as trace:
    for action in json.load(trace):
        obs = client.step(action, expected_step=obs["step"])
assert obs["done"] and obs["observation"]["native_return"] == target
print("Reference return:", obs["observation"]["native_return"], "actions:", obs["step"])
PYCODE
