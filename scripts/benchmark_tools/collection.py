"""For engines that seal via SIGUSR1 and publish collection.ready."""
import re


def validate_sim_hook(task, hook, *, record="final.json"):
    if not re.fullmatch(r"[a-z][a-z0-9_]*[.]json", record):
        raise ValueError("invalid simulator record name")
    # Slow graders have their own wait budgets. Check the operation, not a fixed duration.
    match = re.fullmatch(
        r'kill -USR1 \$\(cat /data/server\.pid\); i=0; while \[ ! -f /data/collection\.ready \] '
        r'&& \[ \$i -lt ([1-9][0-9]*) \]; do sleep 1; i=\$\(\(i\+1\)\); done; '
        r'test -f /data/collection\.ready && test -f /data/' + re.escape(record), hook.get('command', ''))
    timeout = hook.get('timeout_sec')
    if not match or type(timeout) is not int or timeout <= int(match[1]):
        raise ValueError(f'{task.name}: invalid simulator collection command or timeout')
