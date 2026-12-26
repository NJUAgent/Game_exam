#!/bin/bash
set -euo pipefail
cd /app
python3 - <<'ORACLE'
from game_client import GameClient
game = GameClient()
before = game.observe()
after = game.step('shoot 06219835 2358000 -084556 +441985 0000000', expected_step=before['step'])
assert after['done']
print(after['observation']['score'])
ORACLE
