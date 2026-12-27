#!/bin/bash
set -euo pipefail
python3 - <<'PYCODE'
from http.client import IncompleteRead
from game_client import GameClient

client = GameClient(request_timeout=600)
obs = client.observe()
submissions = 0
while not obs["done"] and submissions < 400:
    state = obs["observation"]["observation"]       # the native battle state
    acts = state.get("available_actions") or []     # ["<index>: <order>", ...]
    if not acts:                                    # battle still settling (team preview)
        obs = client.observe()
        continue
    # Heuristic: prefer the first attacking move (index >= 7), else any legal action.
    moves = [a for a in acts if int(a.split(":")[0]) >= 7]
    action = moves[0].split(":")[0] if moves else acts[0].split(":")[0]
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
