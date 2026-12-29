"""Fail-closed simulator admission from the read-only monitor clock."""
from datetime import datetime, timezone
import json
from pathlib import Path

WALL_SECONDS = 600
MONITOR_CLOCK = Path("/run/chess-clock/usage.json")
TRACE = "chess-clock.jsonl"


def monitor_deadline(path=MONITOR_CLOCK):
    data = json.loads(path.read_text(encoding="utf-8"))
    if type(data.get("time_limit_s")) is not int or data["time_limit_s"] != WALL_SECONDS:
        raise ValueError("invalid monitor clock budget")
    dt = datetime.strptime(data["deadline_utc"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    return int(dt.timestamp()) * 10**9


def verify_admission(rows, final):
    if not rows:
        raise ValueError("missing trusted Chess clock trace")
    seal = rows[-1]
    actions = rows[:-1]
    cutoff = seal.get("deadline_ns")
    end = seal.get("at_ns")
    if (seal.get("event") != "sealed" or type(cutoff) is not int or type(end) is not int
            or final["steps"] != len(actions) or (final["reason"] == "time_limit" and end < cutoff)):
        raise ValueError("Chess clock seal does not match result")
    earliest = cutoff - WALL_SECONDS * 10**9
    seen = set()
    for step, row in enumerate(actions, 1):
        at = row.get("at_ns")
        rid = row.get("request_id")
        if (row.get("event") != "accepted" or row.get("step") != step or row.get("deadline_ns") != cutoff
                or type(at) is not int or not earliest <= at < cutoff or at > end
                or not isinstance(rid, str) or not rid or rid in seen):
            raise ValueError("invalid Chess action admission")
        seen.add(rid)
        earliest = at
