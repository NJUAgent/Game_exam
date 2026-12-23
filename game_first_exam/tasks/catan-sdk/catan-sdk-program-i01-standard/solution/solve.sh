#!/bin/sh
set -eu
# Exercise the actual player image, mounted volumes and public protocol before the sample runs.
cd /app
python - <<'PY'
from importlib.util import find_spec
from pathlib import Path

from catan.engine.engine import CatanEngine
from catan.players.basic_player import BasicPlayer
from game_client import GameClient

assert not any(find_spec(k) for k in ("city_bot", "submissions", "instance_schema", "match_evidence"))
assert not any(Path(p).exists() for p in ("/srv/instance.json", "/evidence", "/channel", "/tests/instance.json",
                                          "/submission/solution.py", "/data/final.json", "/app/.git",
                                          "/root/.codex/sessions", "/tmp/codex-home/sessions"))
spec = GameClient().wait_ready()
assert set(spec) == {"adapter_version", "capabilities", "action_schema", "protocol", "reset_budget",
                     "max_steps", "timing", "observation_profile"}
assert spec["max_steps"] == 80 and spec["reset_budget"] == 0
PY
cp /app/example.py /submission/solution.py
