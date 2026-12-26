#!/bin/bash
set -euo pipefail
cd /app
python3 - <<'ORACLE'
from game_client import GameClient
game = GameClient()
before = game.observe()
after = game.step('shoot 01481511 1572000 +166180 -306998 1179592', expected_step=before['step'])
assert after['done']
print(after['observation']['score'])
ORACLE
