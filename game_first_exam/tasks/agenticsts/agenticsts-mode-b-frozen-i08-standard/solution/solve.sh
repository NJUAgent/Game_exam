#!/bin/bash
set -euo pipefail
python3 - <<'PYCODE'
import json
from game_client import GameClient
c=GameClient(request_timeout=90);s=c.observe()
for _ in range(128):
 if s['done']:break
 o=s['observation'];a=o['available_actions']
 if 'choose_map_node' in a:cmd={'action':'choose_map_node','option_index':o['map']['available_nodes'][0]['index']}
 elif 'end_turn' in a:cmd={'action':'end_turn'}
 else:break
 s=c.step(json.dumps(cmd),s['step'])
print('Protocol smoke step',s['step'],'done',s['done'])
PYCODE
