#!/bin/bash
set -euo pipefail
python3 - <<'PYCODE'
from http.client import IncompleteRead
from game_client import GameClient


def priority(listing, opponents):
    # Native doubles targets +1/+2 are opponents, -1/-2 are our own slots.
    # An untargeted move can be a spread move, self move or field effect.
    index, order = listing.split(": ", 1)
    if int(index) < 7:
        return (2, 0)
    last = order.split()[-1]
    if last in ("-1", "-2"):
        return (3, 0)
    if last in ("1", "2") and order != "/choose move 1":
        target = opponents[int(last) - 1]
        if target and not target["fainted"]:
            return (0, target["hp_fraction"])
    return (1, 0)


client = GameClient(request_timeout=600)
obs = client.observe()
submissions = 0
while not obs["done"]:
    state = obs["observation"]["observation"]       # the native battle state
    acts = state.get("available_actions") or []     # ["<index>: <order>", ...]
    if not acts:
        raise RuntimeError("no legal action at a live decision")
    choice = min(acts, key=lambda a: priority(a, state["opponent_active"]))
    action = choice.split(":")[0]
    # A long opponent turn can outlast the proxy connection. The server
    # deduplicates only identical submissions with the same request ID.
    request_id = f"oracle-{obs['step']}"
    for attempt in range(10):
        try:
            obs = client.step(action, obs["step"], request_id=request_id)
            break
        except (ConnectionError, IncompleteRead):
            if attempt == 9:
                raise
    submissions += 1
print("episode finished: done", obs["done"], "at public step", obs["step"],
      "after", submissions, "submissions")
PYCODE
