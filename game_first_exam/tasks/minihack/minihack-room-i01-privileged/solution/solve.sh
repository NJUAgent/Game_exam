#!/bin/bash
set -euo pipefail
/app/minihack_python - <<'PYCODE'
import json
from privileged import Session
session = Session()
try:
    with open('/solution/actions.json') as source:
        actions = json.load(source)
    result = session.replay(actions)
    if not result['success'] or result != session.status():
        raise RuntimeError('reference replay failed')
    session.save()
finally:
    session.close()
PYCODE
