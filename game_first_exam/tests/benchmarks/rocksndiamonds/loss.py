from game_client import GameClient

game = GameClient()
state = game.observe()
moves = "down up right down right right right right down down left down right down right up up left down down right left".split()
for move in moves:
    if state["done"]:
        break
    state = game.step(move, state["step"])
