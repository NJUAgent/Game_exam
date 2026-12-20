"""Reverse immediately in every match."""
from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    move = "NORTH" if state["observation"]["step"] == 0 else "SOUTH"
    state = game.step(move, expected_step=state["step"])
