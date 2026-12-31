#!/bin/bash
set -eu
mkdir -p /app/output
cat > /app/output/gen.py <<'PY'
import random

rng = random.Random(0)


def choose(data):
    actions = data["legal_actions"]
    shop = [p for p in data["state"]["shop"] if p["slot_type"] == "pet"]
    purchases = [a for a in actions if 1 <= a <= 6]
    if purchases:
        def value(a):
            pet = shop[a - 1]
            return (pet["attack"] + pet["health"], a)
        return max(purchases, key=value)
    upgrades = [a for a in actions if 17 <= a < 57]
    if upgrades:
        return rng.choice(upgrades)
    food = [a for a in actions if 7 <= a < 17 or a in (63, 64)]
    if food:
        return rng.choice(food)
    return 62 if 62 in actions else 0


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
