#!/bin/bash
set -euo pipefail
python3 - <<'PY'
from pathlib import Path
from game_client import GameClient

game = GameClient()
obs = game.observe()
for action in Path("/solution/actions.txt").read_text().splitlines():
    obs = game.step(action, expected_step=obs["step"])
    assert obs["observation"]["accepted"], action
assert obs["done"] and obs["observation"]["remaining_tiles"] == 0
print(obs["observation"]["points"], "native points")
PY
