from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    state = game.step('{"stroke":[],"frames":1}', state["step"])
