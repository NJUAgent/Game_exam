"""Stay at the opening without moving the mouse or pressing any keys."""

from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    state = game.step("0 0 - 60", expected_step=state["step"])
