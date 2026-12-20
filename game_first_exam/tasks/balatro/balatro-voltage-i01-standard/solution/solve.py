"""Follow the verified public-client route for the observed hand."""
import json
from pathlib import Path

from game_client import GameClient


game = GameClient()
folder = Path(__file__).parent
route = json.loads((folder / "route.json").read_text())
state = game.observe()
for move in route[:18]:
    state = game.step(move, state["step"])

# Two native builds can deal different cards after the same opening.
hand = state["observation"]["hand"]
if hand[0].get("key") == "C_A" or hand[1].get("key") == "D_T":
    route = json.loads((folder / "route-alt.json").read_text())
for move in route[18:]:
    if state["done"]:
        break
    state = game.step(move, state["step"])
