"""Stay against the entrance wall without advancing."""
from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    action = "left"
    state = game.step(action, state["step"])
