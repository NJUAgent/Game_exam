"""Drive directly into the red group on board six."""
from game_client import GameClient

game = GameClient()
state = game.observe()
for move in ["180,160,0,-52"] * 24 + ["180,138,0,-56"] * 18:
    if state["done"]:
        break
    state = game.step(move, state["step"])
