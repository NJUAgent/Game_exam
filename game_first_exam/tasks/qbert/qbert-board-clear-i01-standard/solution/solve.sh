#!/bin/bash
set -euo pipefail
cd /app/output
python3 - <<'PYCODE'
from pathlib import Path

actions = Path("/solution/actions.json").read_text().strip()
Path("reference.py").write_text(
    "import os\nfrom pathlib import Path\nfrom game_client import GameClient\n"
    "assert 'OPENAI_API_KEY' not in os.environ\n"
    "assert not os.access(__file__, os.W_OK)\n"
    "assert not Path('/data').exists() and not Path('/srv/instance.json').exists()\n"
    "game = GameClient()\nobs = game.observe()\n"
    f"for action in {actions}:\n"
    "    obs = game.step(action, expected_step=obs['step'])\n"
)
PYCODE
echo pass > noop.py
python3 /app/submit.py noop.py > attempt-1.json
python3 /app/submit.py reference.py > attempt-2.json
python3 /app/submit.py noop.py > attempt-3.json
if python3 /app/submit.py noop.py > attempt-4.json; then exit 1; fi
python3 - <<'PYCODE'
import json
from pathlib import Path

def read(number):
    return json.loads(Path(f"attempt-{number}.json").read_text())

assert [read(number)["primary_score"] for number in (1, 2, 3)] == [0.0, 100.0, 0.0]
assert read(3)["best_score"] == 100.0
assert "three attempts" in read(4)["error"]
PYCODE
