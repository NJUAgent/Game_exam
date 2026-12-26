#!/bin/bash
set -euo pipefail

python3 - <<'PYCODE'
from game_client import GameClient
game = GameClient()
from pathlib import Path
game.request('/policy', {'source': Path('/solution/policy.py').read_text()})
obs = game.observe()
while not obs['done']:
    obs = game.step('advance', obs['step'])
print('Reference policy completed', obs['step'], 'native steps.')
PYCODE
