#!/bin/bash
set -euo pipefail
mkdir -p /app/output
cat > /app/output/gen.py <<'PY'
from game_client import GameClient
client = GameClient()
obs = client.observe()
while not obs['done']:
    legal = obs['observation']['game']['legal_actions']
    obs = client.step(legal[0], expected_step=obs['step'])
assert obs['observation']['hands_completed'] == obs['observation']['total_hands']
PY
python3 /app/output/gen.py
