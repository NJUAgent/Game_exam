#!/bin/bash
set -euo pipefail
python3 - <<'PY'
from pathlib import Path
from game_client import GameClient

client = GameClient()
obs = client.observe()
result = client.step("LAUNCH " + Path("/solution/launch.txt").read_text().strip(), expected_step=obs["step"])
assert result["done"] and result["observation"]["status"] == "Goal reached"
print(result["observation"]["last_flight"]["flight_ticks"], "native flight ticks")
PY
