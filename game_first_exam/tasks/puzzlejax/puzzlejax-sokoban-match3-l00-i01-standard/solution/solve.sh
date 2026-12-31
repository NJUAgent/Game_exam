#!/bin/bash
set -euo pipefail
python3 - <<'PYCODE'
import json
from game_client import GameClient
c=GameClient(startup_timeout=600.0, request_timeout=240.0);o=c.observe()
for action in json.load(open('/solution/actions.json')):
 if o['done']: break
 o=c.step(action,expected_step=o['step'])
print('Reference accepted actions:',o['step'],'done:',o['done'])
PYCODE
