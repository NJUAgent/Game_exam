"""Drive the public client with a frozen mouse trace or a 3D smoke input."""
import json
from pathlib import Path

from game_client import GameClient

path = Path(__file__).with_name("actions.json")
actions = json.loads(path.read_bytes()) if path.exists() else [{"keys": [], "wait_seconds": 0.05}]
game = GameClient(startup_timeout=720, request_timeout=330)
state = game.observe()
if not game.save_image(state, "/app/output/start.png"):
    raise RuntimeError("missing initial frame")
for action in actions:
    state = game.step(json.dumps(action), expected_step=state["step"])
    if not state["observation"]["accepted"]:
        raise RuntimeError("rejected reference action")
if path.exists() and (not state["done"] or state["observation"]["outcome"] != "success"):
    raise RuntimeError("image reference did not complete the native task")
print(state["step"], state["observation"]["outcome"])
