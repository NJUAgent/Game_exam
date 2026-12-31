#!/bin/bash
set -eu
mkdir -p /app/output
cat > /app/output/gen.py <<'PY'
import random

rng = random.Random(0)


def choose(data):
    return rng.choice(data["legal_actions"])


if __name__ == "__main__":
    from game_client import GameClient

    game = GameClient()
    state = game.observe()
    while not state["done"]:
        choice = choose(state["observation"])
        state = game.step(str(choice), expected_step=state["step"])
    print("Accepted decisions", state["step"])
PY
python3 /app/output/gen.py
