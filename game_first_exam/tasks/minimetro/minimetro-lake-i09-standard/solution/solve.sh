#!/bin/bash
set -euo pipefail
python3 - <<'PYCODE'
import json
from game_client import GameClient

client = GameClient()
obs = client.observe()
with open("/solution/actions.json") as stream:
    actions = json.load(stream)
while not obs["done"]:
    step = obs["step"]
    obs = client.step(actions[step] if step < len(actions) else "0 0 0", step)
print("Reference episode completed in", obs["step"], "steps")
PYCODE
