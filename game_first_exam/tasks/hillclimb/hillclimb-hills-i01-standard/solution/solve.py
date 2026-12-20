"""Use predictive pitch feedback on the live chassis."""
from game_client import GameClient

game = GameClient()
state = game.observe()
while not state["done"]:
    car = state["observation"]
    pitch = (car["pitch"] + 0.12 * car["pitch_rate"] + 3.14159) % (2 * 3.14159) - 3.14159
    state = game.step("gas" if pitch < 0.32 else "reverse", state["step"])
