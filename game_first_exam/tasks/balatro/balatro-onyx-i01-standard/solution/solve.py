"""Play the fixed opening through the public game client."""
import json
from pathlib import Path

from game_client import GameClient


game = GameClient()
route = json.loads(Path(__file__).with_name("route.json").read_text())
state = game.observe()
for move in route:
    if state["done"]:
        break
    state = game.step(move, state["step"])
