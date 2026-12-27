from game_client import GameClient

game = GameClient()
state = game.observe()
state = game.step("pick1", state["step"])
while not state["done"]:
    state = game.step('wait', state["step"])
