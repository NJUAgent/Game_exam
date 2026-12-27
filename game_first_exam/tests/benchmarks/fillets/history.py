"""Escape, undo the escape, redo it, then finish via the public client."""
import json
from pathlib import Path

from game_client import GameClient

task = Path(__file__).resolve().parents[3] / "tasks/fillets/fillets-harbor-i01-standard"
route = json.loads((task / "solution/route.json").read_text())
game = GameClient()
state = game.observe()
for action in [*route[:6], "undo", "redo", *route[6:]]:
    if state["done"]:
        break
    state = game.step(action, state["step"])
