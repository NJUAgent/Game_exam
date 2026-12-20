from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    action = '0'
    state = game.step(action, state["step"])
