from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    move = "launch" if state["step"] % 2 == 0 else "both"
    state = game.step(move, state["step"])
