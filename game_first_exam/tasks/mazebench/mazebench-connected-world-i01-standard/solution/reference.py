"""Public-command smoke route to one gem, not a full-world solution."""
from game_client import GameClient

ROUTE = "RRRRRRRRRRUUULLUUUULLLLLLLLLUUUURRRUUULLUUUUURRRRRRRRDDRRUULLRUUUURUULLLUULLLLLLRRRDDDDLLLUDLLLLUU"


def main():
    client = GameClient()
    state = client.observe()
    for direction in ROUTE:
        if state["done"]:
            break
        command = {"U": "up", "D": "down", "L": "left", "R": "right"}[direction]
        state = client.step(command, expected_step=state["step"])
    print("Gems collected", state["observation"]["gems_collected"])
    assert state["observation"]["gems_collected"] == 1


if __name__ == "__main__":
    main()
