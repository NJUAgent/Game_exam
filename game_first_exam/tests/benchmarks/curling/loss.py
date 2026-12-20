from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    state = game.step('0 500 1', state["step"])
