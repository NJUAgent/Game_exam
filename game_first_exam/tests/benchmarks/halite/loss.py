"""Keep the opening bank. A passive controller should lose every fixture."""
from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    state = game.step("{}", state["step"])
