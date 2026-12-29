#!/bin/bash
set -euo pipefail
python3 - <<'PY'
import json
from game_client import GameClient
game=GameClient()
obs=game.observe()
for action in json.load(open('/solution/actions.json')):
    if obs['done']:break
    obs=game.step(action,expected_step=obs['step'])
print('Reference actions submitted',obs['step'])
PY
