#!/bin/bash
set -euo pipefail
cd /app
python3 - <<'ORACLE'
from game_client import GameClient
game = GameClient()
before = game.observe()
after = game.step('shoot 01231593 0890800 +000000 +000000 0000000', expected_step=before['step'])
assert after['done']
print(after['observation']['score'])
ORACLE
