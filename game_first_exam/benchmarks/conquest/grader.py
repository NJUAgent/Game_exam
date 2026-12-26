"""Read only the final file collected by Harbor. Practice requests cannot submit a bot."""
import errno
import json
import os
from pathlib import Path
import stat

from adapter import ROOT, LIMIT, check_source, digest
from event import save
from instance_schema import PROGRAM, validate


def submission(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError as exc:
        if exc.errno in (errno.ENOENT, errno.ELOOP, errno.ENXIO):
            return None
        raise
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > LIMIT:
            return None
        with os.fdopen(fd, "rb", closefd=False) as f:
            raw = f.read(LIMIT + 1)
    finally:
        os.close(fd)
    try:
        check_source(raw)
    except ValueError:
        return None
    return None if raw == (ROOT / "kit/starter.js").read_bytes() else raw


def grade(instance, evidence, path, out):
    cfg = json.loads(instance.read_bytes())
    validate(cfg)
    ev = json.loads(evidence.read_bytes())
    if ev["protocol"] != PROGRAM or ev["instance_sha256"] != digest(instance.read_bytes()):
        raise ValueError("inconsistent evidence")
    if type(ev["practice_used"]) is not int or ev["practice_used"] < 0:
        raise ValueError("invalid practice count")
    release = json.loads((ROOT / "SOURCE.json").read_text())
    if digest((ROOT / "package-lock.json").read_bytes()) != release["npm_sha256"]:
        raise ValueError("inconsistent dependency lock")
    raw = submission(path)
    record = dict(protocol=PROGRAM, family=cfg["family"],
                  practice_used=ev["practice_used"], instance_sha256=ev["instance_sha256"],
                  engine_commit=release["commit"], development_s=cfg["development_s"],
                  source_sha256=digest(raw) if raw else None, status="complete" if raw else "no_entry")
    if raw:
        (out / "frozen-bot.js").write_bytes(raw)
    save(out / "event.json", record)
    present = int(raw is not None)
    canonical = json.dumps(cfg, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    save(out / "final.json", dict(schema=PROGRAM, benchmark=cfg["benchmark"], family=cfg["family"],
         instance_sha256=digest(canonical), submission_sha256=record["source_sha256"],
         reason=record["status"], success=present, result_valid=True, steps=0,
         metrics=dict(submission_present=present)))
    return dict(success=present, steps=0, infra_error=0, result_valid=1, sim_error=0, environment_error=0,
                primary_score=present, primary_metric="submission_present",
                native_metrics=dict(submission_present=present))


if __name__ == "__main__":
    out = Path("/logs/verifier")
    try:
        metrics = grade(ROOT / "instance.json", Path("/data/final.json"), Path("/app/output/bot.js"), out)
    except Exception as exc:
        save(out / "metrics.json", dict(success=0, result_valid=False, infra_error=1,
                                        error=f"{type(exc).__name__}: {exc}"))
        raise
    save(out / "metrics.json", metrics)
    save(out / "reward.json", {k: v for k, v in metrics.items() if type(v) in (int, float)})
    (out / "reward.txt").write_text(str(metrics["success"]) + "\n")
