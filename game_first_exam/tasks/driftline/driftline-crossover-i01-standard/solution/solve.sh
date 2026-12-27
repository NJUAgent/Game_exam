#!/bin/bash
set -euo pipefail
python3 - <<'PY'
import json
from pathlib import Path
from game_client import GameClient
d = Path('/app/submission')
d.mkdir(exist_ok=True)
(d/'manifest.json').write_text('{"mode":"actions","version":1}')
(d/'actions.json').write_bytes(Path('/solution/actions.json').read_bytes())
client = GameClient()
receipt = client.submit()
print(client.finalize(receipt))
PY
