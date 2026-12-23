#!/bin/sh
set -eu
# Short integration probe. Exercise a native order and finish each match explicitly.
cat > /submission/solution.py <<'PY'
from openra_env.models import OpenRAAction

deployed = False


def act(obs):
    global deployed
    if not deployed:
        mcv = next(unit for unit in obs["units"] if unit["type"] == "mcv")
        deployed = True
        commands = [{"action": "deploy", "actor_id": mcv["actor_id"]}]
    elif any(building["type"] == "fact" for building in obs["buildings"]):
        commands = [{"action": "surrender"}]
    elif obs["tick"] > 500:
        raise RuntimeError("Deployment not observed")
    else:
        commands = []
    OpenRAAction(commands=commands)
    return commands
PY
