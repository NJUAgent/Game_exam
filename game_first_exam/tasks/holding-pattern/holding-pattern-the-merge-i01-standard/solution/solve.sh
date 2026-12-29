#!/bin/bash
set -euo pipefail
python3 - <<'PYCODE'
import base64
from pathlib import Path
import zlib

from game_client import GameClient

client = GameClient()
obs = client.observe()
source = Path("/solution/MyTower.js").read_bytes()
action = base64.b64encode(zlib.compress(source, 9)).decode("ascii")
reply = client.step(action, expected_step=obs["step"])
data = reply["observation"]
print(data["status"], data["result"])
assert reply["done"] and data["status"] == "native_result"
r = data["result"]
assert r["collisions"] == r["unfinished"] == r["errors"] == 0 and r["score"] <= data["penalty_limit"]
PYCODE
