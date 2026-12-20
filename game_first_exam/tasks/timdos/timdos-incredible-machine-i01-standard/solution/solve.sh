#!/bin/bash
set -euo pipefail
python3 - <<'PYCODE'
import json
from game_client import GameClient

client = GameClient(startup_timeout=180, request_timeout=45)
obs = client.observe()
for action in json.load(open("/solution/actions.json")):
    if obs["done"]:
        break
    obs = client.step(action, obs["step"])
assert obs["done"], "reference has not finished"
print("Reference episode completed in", obs["step"], "steps")
PYCODE
