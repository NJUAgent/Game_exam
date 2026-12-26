"""Offline native WebGL replay. Receives only verified masks, checkpoints and events."""

import gzip
import json
from arena_core import HERE
from adapter import upstream
from match import read, save, sha


def export(folder):
    f = read(folder / "final.json")
    road = read(folder / "road.json")
    if sha(folder / "race.jsonl.gz") != f["trace"]:
        raise ValueError("race checksum")
    keys = []
    checks = {}
    with gzip.open(folder / "race.jsonl.gz", "rt") as fp:
        for line in fp:
            k, frame = json.loads(line)
            if k is not None:
                keys.append(k)
            if frame[0] % 60 == 0 or frame[0] == f["ticks"]:
                checks[str(frame[0])] = [[row[0][i] for i in (0, 1, 2, 5, 8, 9, 10)] for row in frame[1]]
    payload = dict(
        road=road,
        rows=f["results"],
        failures=f["failures"],
        keys=keys,
        checks=checks,
        events=read(folder / "events.json"),
    )
    compact = json.dumps(payload, ensure_ascii=True, separators=(",", ":"), allow_nan=False).replace(
        "<", r"\u003c"
    )
    template = (HERE / "review.html").read_text()
    content = template.replace("/*ARENA_BRIDGE*/", (HERE / "grid.js").read_text()).replace(
        "/*ARENA_DATA*/", compact
    )
    html = upstream().read_text().replace("</body>", content + "\n</body>")
    (folder / "demo.html").write_text(html)
    save(
        folder / "recording.json",
        dict(
            viewer="demo.html",
            video_source="live",
            frames=len(keys) + 1,
            mp4="pending",
            trace=f["trace"],
            renderer=f["renderer"],
        ),
    )
    from summary import render

    render(folder)
