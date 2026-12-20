#!/usr/bin/env python3
"""Display a session estimate inside a Linux coding-agent tool shell."""
import json
import os
from pathlib import Path
import time


def session_start(pid, proc=Path("/proc")):
    # Follow only our own parents. The CLI survives across tool calls, unlike
    # each shell. Read process names and start ticks, never arguments or env.
    start = None
    while pid > 1:
        header, _, tail = (proc / str(pid) / "stat").read_text().rpartition(")")
        name = header.partition("(")[2]
        fields = tail.split()
        if name in {"codex", "claude"} or name.startswith(("codex-", "claude-")):
            start = int(fields[19])  # /proc/PID/stat field 22
        pid = int(fields[1])
    return start


def remaining(limit, start_ticks, ticks_per_second, uptime):
    if start_ticks is None:
        return None
    elapsed = max(0, uptime - start_ticks / ticks_per_second)
    return max(0, int(limit - elapsed))


def main():
    limit = int(os.environ["OTTD_CONTROL_SECONDS"])
    try:
        start = session_start(os.getppid())
        left = remaining(limit, start, os.sysconf("SC_CLK_TCK"), time.clock_gettime(time.CLOCK_BOOTTIME))
    except (OSError, ValueError, IndexError):
        left = None
    print(json.dumps({"control_limit_s": limit, "estimated_time_left_s": left}))


if __name__ == "__main__":
    main()
