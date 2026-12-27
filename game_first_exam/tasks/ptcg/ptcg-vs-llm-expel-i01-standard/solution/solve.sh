#!/bin/bash
set -euo pipefail
python3 - <<'PYCODE'
from game_client import GameClient

client = GameClient(request_timeout=600)
obs = client.observe()
while not obs["done"]:
    obs = client.step("0", obs["step"])
print("Episode completed in", obs["step"], "steps")
PYCODE
