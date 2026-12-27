"""Release every shot straight down the centre at peel weight."""
from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    for action in ("weight peel", "arm", "charge 70", "release", "coast 9999"):
        state = game.step(action, state["step"])
        if state["done"]:
            break
