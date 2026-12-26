"""Two sealed submissions. Run only inside an offline verifier."""
import json
from pathlib import Path
import sys

from adapter import ROOT, digest
from event import play, save
from grader import submission
from instance_schema import PROGRAM, validate
from metric_rules import validate_clock
from render import render
from replay import publish


def match(entries, out):
    instance = (ROOT / "instance.json").read_bytes()
    cfg = json.loads(instance)
    validate(cfg)
    bots, trials = {}, set()
    if {p.name for p in entries.iterdir()} != {"A", "B"}:
        raise ValueError("two entries required")
    for name in ("A", "B"):
        folder = entries / name
        info = json.loads((folder / "event.json").read_bytes())
        validate_clock(info["clock"], info["practice_used"])
        if (info["trial"] in trials or info["trial"] != info["clock"]["trial"]
                or info["protocol"] != PROGRAM or info["family"] != cfg["family"]
                or info["instance_sha256"] != digest(instance) or info["development_s"] != 1800
                or info["status"] not in ("complete", "no_entry")):
            raise ValueError("incompatible submission")
        trials.add(info["trial"])
        if info["status"] == "complete":
            raw = submission(folder / "frozen-bot.js")
            if not raw or digest(raw) != info["source_sha256"]:
                raise ValueError("frozen bot hash mismatch")
            bots[name] = raw
    if len(bots) != 2:
        save(out / "report.json", dict(status="missing_submission", missing=sorted({"A","B"} - bots.keys())))
        return
    result = play(out, bots, cfg["official_seeds"])
    save(out / "report.json", dict(status="complete", **result))
    publish(out, result["games"])
    try:
        render(out, result["games"][0])
    except Exception as exc:
        print(f"Optional MP4 failed: {exc}", file=sys.stderr)


if __name__ == "__main__":
    match(Path("/entries"), Path("/out"))
