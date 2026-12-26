#!/bin/bash
set -euo pipefail
cd /app
python3 - <<'ORACLE'
from game_client import GameClient
game = GameClient()
before = game.observe()
after = game.step('shoot 03951941 0681200 -366027 -261772 1003543', expected_step=before['step'])
assert after['done']
print(after['observation']['score'])
ORACLE
