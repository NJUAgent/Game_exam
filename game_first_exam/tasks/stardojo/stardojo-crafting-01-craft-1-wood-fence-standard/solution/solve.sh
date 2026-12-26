#!/bin/bash
set -eu
cd /solution
python3 - <<'PY'
import json
from game_client import GameClient
game = GameClient(startup_timeout=90, request_timeout=45)
state = game.observe()
for action in json.load(open("actions.json")):
    if state["done"]:
        break
    state = game.step(action, state["step"])
PY
