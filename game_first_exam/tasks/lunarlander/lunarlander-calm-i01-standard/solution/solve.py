from game_client import GameClient


def pilot(state):
    x, y, vx, vy, angle, spin, left, right = state
    target = max(-0.4, min(0.4, 0.5 * x + vx))
    tilt = (target - angle) * 0.5 - spin
    lift = (0.55 * abs(x) - y) * 0.5 - 0.5 * vy
    if left or right:
        tilt, lift = 0, -vy * 0.5
    if lift > abs(tilt) and lift > 0.05:
        return "2"
    if abs(tilt) > 0.05:
        return "3" if tilt < 0 else "1"
    return "0"


if __name__ == "__main__":
    game = GameClient()
    state = game.observe()
    while not state["done"]:
        state = game.step(pilot(state["observation"]["state"]), state["step"])
