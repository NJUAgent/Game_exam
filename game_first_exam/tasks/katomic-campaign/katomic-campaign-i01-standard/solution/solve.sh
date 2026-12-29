#!/bin/bash
set -euo pipefail
python3 - <<'PY'
from katomic_client import GameClient

client = GameClient()
water = ["3 10 R", "7 10 U", "7 9 R", "11 9 U", "9 8 L", "4 5 L", "3 5 D", "3 8 R",
         "6 8 U", "6 4 R", "8 8 U", "11 8 L", "8 4 R", "8 8 U", "8 4 R"]
acid = ["5 8 U", "7 7 L", "6 7 U", "6 4 L", "5 4 U", "5 7 D", "5 9 R", "8 9 U", "8 4 L"]
assert len(client.levels()) == 83
assert client.skip()["observation"]["level"] == 2
assert client.select_level(1)["observation"]["level"] == 1
for number, actions in [(1, water), (1, water), (36, acid)]:
    client.select_level(number)
    view = client.restart()
    for action in actions:
        view = client.step(action, view["step"])
    assert view["observation"]["last_solved"] == number
    assert view["observation"]["level"] == number + 1
assert client.progress()["completed"] == [1, 36]
print(client.progress())
PY
