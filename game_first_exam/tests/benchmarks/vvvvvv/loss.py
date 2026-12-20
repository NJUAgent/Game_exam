"""Stay at the opening platform. Zero gates must yield zero credit."""
from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    state = game.step("wait", state["step"])
