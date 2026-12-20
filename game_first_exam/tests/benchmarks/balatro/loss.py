from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    action = 'play 0'
    state = game.step(action, state["step"])
