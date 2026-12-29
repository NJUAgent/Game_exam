#!/bin/bash
set -euo pipefail
python3 - <<'PY'
import math
from game_client import GameClient

client = GameClient()
reply = client.observe()
discrete = client.spec()["capabilities"]["action_mode"] == "enum"
side = 1 if reply["observation"]["heading"] >= 0 else -1
switched = False
while not reply["done"]:
    obs = reply["observation"]
    heading, rate, bearing = obs["heading"], obs["heading_rate"], obs["bearing_to_target"]
    if side * bearing < -0.82:
        switched = True
    desired = -side * max(0.84, -side * bearing) if switched else side * 0.92
    error = (desired - heading + math.pi) % (2 * math.pi) - math.pi
    backward = abs(heading) < math.pi / 6 and obs["speed"] < 0.12 and abs(rate) < 0.009
    rudder = max(-1, min(1, -17 * (error - 13 * rate) * (-1 if backward else 1)))
    action = str(int(rudder > 0.35) - int(rudder < -0.35)) if discrete else f"{rudder:.12f}"
    reply = client.step(action, expected_step=reply["step"])
assert reply["observation"]["normalized_distance"] < 2.1 / 25, reply
print(reply["step"], "native sailing steps")
PY
