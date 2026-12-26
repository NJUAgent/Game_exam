#!/bin/bash
set -euo pipefail
python3 - <<'PYCODE'
from pathlib import Path
from game_client import GameClient
game = GameClient()
source = Path('/solution/policy.py').read_text()
game.request('/candidate', {'source':source})
game.request('/practice', {'index':0, 'source':source})
game.request('/finish', {})
PYCODE
