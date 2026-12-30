#!/bin/bash
set -eu
cp /solution/controller.js /app/output/controller.js
cd /app
python3 - <<'PY'
from game_client import status, practice, submit
print(status())
print(practice(489649, "rush", limit=100)["ticks"])
print(submit())
PY
