#!/bin/sh
# No-action reference policy for measuring the unattended base.
set -eu
cd /app
python - <<'PY'
import base64
from itertools import cycle
import json
from pathlib import Path

from game_client import GameClient

client = GameClient(url="http://sim:8000", startup_timeout=120)
obs = client.observe()
out = Path("/logs/artifacts")
out.mkdir(parents=True, exist_ok=True)
(out / "start.png").write_bytes(base64.b64decode(obs["observation"]["image_png_base64"]))
actions = json.loads(Path("/solution/actions.json").read_text())
for action in cycle(actions):
    if obs["done"]:
        break
    obs = client.step(action, expected_step=obs["step"])
assert obs["done"]
(out / "end.png").write_bytes(base64.b64decode(obs["observation"]["image_png_base64"]))
PY
