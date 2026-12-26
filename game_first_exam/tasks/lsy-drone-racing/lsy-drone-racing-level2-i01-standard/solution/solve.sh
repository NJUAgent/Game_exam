#!/bin/bash
set -eu
mkdir -p /app/output/submission
cp /solution/controller.py /app/output/submission/controller.py
cd /app
python3 - <<'PY'
from game_client import GameClient
import numpy as np

game = GameClient()
course = game.level0()
course["track"]["gates"][0]["pos"][0] += .03
obs, info = game.reset(course, seed=77)
assert np.isclose(obs["gates_pos"][0, 0], .53)
a = np.zeros(16, dtype=np.float32)
a[:3], a[9:13] = obs["pos"], obs["quat"]
game.step(a)
PY
