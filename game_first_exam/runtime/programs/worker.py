"""Private worker entry point; load submitted code only after dropping privileges."""
import importlib.util
import json
import os
from pathlib import Path
import resource
import sys

# This directory also carries the existing shared sandbox, frozen by the task.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sandbox import limits, restrict_bot

uid, entry = int(sys.argv[1]), Path(sys.argv[2])
recover_errors = sys.argv[3:] == ['--recover-errors']
limits(uid)
# Native per-action deadlines are enforced by the caller. Bound the entire
# worker as an additional infrastructure guard, not an artificial episode cap.
resource.setrlimit(resource.RLIMIT_CPU, (60, 61))
restrict_bot()
wire = sys.stdout
sys.stdout = sys.stderr
try:
    spec = importlib.util.spec_from_file_location('submitted_policy', entry)
    policy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(policy)
    if not callable(getattr(policy, 'act', None)):
        raise ValueError('agent.py must define act(observation)')
    print(json.dumps({'ready': True}), file=wire, flush=True)
    for line in sys.stdin:
        try:
            action = policy.act(json.loads(line))
            reply = json.dumps({'action': action}, allow_nan=False)
        except Exception as exc:
            if not recover_errors:
                raise
            # HTTP game callbacks may fail one request and recover next turn.
            # Preserve this process's memory; never restart the policy silently.
            reply = json.dumps({'error': type(exc).__name__+': '+str(exc)})
            print(reply, file=sys.stderr, flush=True)
        print(reply, file=wire, flush=True)
except Exception as exc:
    print(json.dumps({'error': type(exc).__name__+': '+str(exc)}), file=wire, flush=True)
    raise
