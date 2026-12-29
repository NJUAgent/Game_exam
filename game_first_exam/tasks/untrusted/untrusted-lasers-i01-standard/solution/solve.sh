#!/bin/bash
set -euo pipefail
python3 - <<'PY'
import base64
from pathlib import Path
from game_client import GameClient

game = GameClient()
edit = "EDIT " + base64.b64encode(Path("/solution/edits.json").read_bytes()).decode("ascii")
obs = game.observe()
for action in (edit, *Path("/solution/moves.txt").read_text().strip()):
    obs = game.step(action, expected_step=obs["step"])
assert obs["done"] and obs["observation"]["exited"]
print(obs["observation"]["score"], "points")
PY
