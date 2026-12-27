from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    state = game.step('putt 180 20', state["step"])
