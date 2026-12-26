#!/bin/bash
set -euo pipefail
cd /app
python3 - <<'ORACLE'
from game_client import GameClient
game = GameClient()
before = game.observe()
after = game.step('shoot 06148194 2043600 -011312 -328054 0000000', expected_step=before['step'])
assert after['done']
print(after['observation']['score'])
ORACLE
