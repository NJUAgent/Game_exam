"""Drive the public client with a frozen mouse trace or a 3D smoke input."""
import json
from http.client import IncompleteRead
from urllib.error import URLError
from uuid import uuid4
from pathlib import Path

from game_client import GameClient

path = Path(__file__).with_name("actions.json")
actions = json.loads(path.read_bytes()) if path.exists() else [{"keys": [], "wait_seconds": 0.05}]
game = GameClient(startup_timeout=720, request_timeout=330)
state = game.observe()
if not game.save_image(state, "/app/output/start.png"):
    raise RuntimeError("missing initial frame")
for action in actions:
    # A long native frame may finish after the connection closes. Resend the
    # same request so the server can return the cached reply without advancing.
    payload, step, key = json.dumps(action), state["step"], str(uuid4())
    for attempt in range(4):
        try:
            state = game.step(payload, expected_step=step, request_id=key)
            break
        except (ConnectionError, TimeoutError, URLError, IncompleteRead):
            if attempt == 3:
                raise
    if not state["observation"]["accepted"]:
        raise RuntimeError("rejected reference action")
if path.exists() and (not state["done"] or state["observation"]["outcome"] != "success"):
    raise RuntimeError("image reference did not complete the native task")
print(state["step"], state["observation"]["outcome"])
