"""Write the native offline spectator with recorded orders as non-executable data."""

import json
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def template():
    html = Path(__file__).with_name("viewer.html").read_text()
    if html.count("__MATCH_DATA__") != 1:
        raise ValueError("invalid spectator template")
    return html


def render(folder, row, labels=None):
    events = [
        json.loads(line) for line in (folder / "log.jsonl").read_bytes().splitlines()
    ]
    start, result = events[0], events[-1]
    if (
        start["type"] != "start"
        or start["sim_version"] != "sim-5b029590482b"
        or start["seed"] != row["seed"]
        or result["type"] != "result"
        or result["tick"] != row["ticks"]
        or result["hash"] != row.get("hash", result["hash"])
    ):
        raise ValueError("replay metadata mismatch")
    if labels is None:
        labels = ["Entry A", row["bot"].title() if row["bot"] else "Entry B"]
        if row["seat"] == 2:
            labels.reverse()
    data = dict(
        start=start,
        labels=labels,
        commands=[[e["t"], e["p"], e["cmd"]] for e in events if e["type"] == "cmd"],
        checkpoints=[[e["t"], e["hash"]] for e in events if e["type"] == "state"],
        result=dict(
            tick=result["tick"],
            hash=result["hash"],
            end=row["end"],
            winner=row["winner"],
        ),
    )
    # Even an adversarial chat command must stay inside the JSON script element.
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )
    (folder / "replay.html").write_text(template().replace("__MATCH_DATA__", payload))
