#!/bin/bash
set -euo pipefail
python3 - <<'ORACLE'
from pathlib import Path
from spacechem_client import SpaceChem
g = SpaceChem(request_timeout=180)
for path in sorted(Path('/solution').glob('design*.txt')):
    obs = g.simulate(path.read_text())['observation']
    print(obs)
    assert obs['last']['status'] == 'solved'
assert obs['frontier']
ORACLE
