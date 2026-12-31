#!/bin/bash
set -euo pipefail
python3 - <<'PYCODE'
from game_client import GameClient
client = GameClient()
obs = client.observe()
while not obs['done']:
    obs = client.step('{}', expected_step=obs['step'])
print('Waiting-policy baseline ended:', obs['step'])
PYCODE
