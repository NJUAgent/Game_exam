#!/bin/bash
set -euo pipefail
python3 - <<'PY'
import json
from game_client import GameClient

client = GameClient()
obs = client.observe()
with open("/solution/actions.json") as trace:
    for action in json.load(trace):
        assert not obs["done"]
        obs = client.step(action, expected_step=obs["step"])
        assert obs["observation"]["accepted"], obs["observation"]["tick"]
assert obs["done"] and obs["observation"]["solved"]
print("Lix native rescue", obs["observation"]["saved"], "in", obs["step"], "actions")
PY
