#!/bin/bash
set -euo pipefail
python3 - <<'PYCODE'
from http.client import IncompleteRead
from game_client import GameClient

client = GameClient(request_timeout=600)
obs = client.observe()
while not obs["done"]:
    # A long opponent turn can outlast the proxy connection. The server
    # deduplicates only identical submissions with the same request ID.
    request_id = f"oracle-{obs['step']}"
    for attempt in range(10):
        try:
            obs = client.step("0", obs["step"], request_id=request_id)
            break
        except (ConnectionError, IncompleteRead):
            if attempt == 9:
                raise
print("Episode completed in", obs["step"], "steps")
PYCODE
