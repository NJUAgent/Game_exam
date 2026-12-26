#!/bin/bash
set -euo pipefail
python3 - <<'PYCODE'
import json
from game_client import GameClient
client=GameClient()
obs=client.observe()
for action in json.load(open("/solution/actions.json")):
    if obs["done"]: break
    obs=client.step(action,obs["step"])
assert obs["done"] and obs["observation"]["months_remaining"] == 0
stats = obs["observation"]["stats"]
assert stats["population"] > 0 and obs["observation"]["zero_funds_months"] < 12
print(stats["population"], stats["score"], stats["funds"])
PYCODE
