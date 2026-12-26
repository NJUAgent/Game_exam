"""Derive a private race roster after four independent Harbor verifier collections."""

import argparse
from pathlib import Path
import re

from arena_core import check, config, PROTOCOL, HERE, hardware
from check_seal import verify
from match import engine_hash, read, save
from prepare import digest as task_digest, validate_plan


def summarise(path):
    import json
    import statistics

    episodes = {}
    captures = []
    if path.exists():
        for line in path.open():
            r = json.loads(line)
            if not hardware(r["renderer"]):
                raise ValueError("practice did not use NVIDIA")
            old = episodes.get(r["episode"], {})
            if r["op"] == "observe" and r["views"] > old.get("views", 0):
                captures.append(r["seconds"])
            episodes[r["episode"]] = r
    return dict(
        episodes=len(episodes),
        views=sum(r["views"] for r in episodes.values()),
        observe_median_ms=round(statistics.median(captures) * 1000, 3) if captures else None,
    )


def collect(plan, jobs, roster):
    grid = validate_plan(plan)
    if len(grid) != 4 or len({r["label"] for r in grid}) != 4:
        raise ValueError("four unique entrants")
    family = grid[0]["profile"]["family"]
    mode = grid[0]["profile"]["mode"]
    entrants = []
    data = []
    for slot, row in enumerate(grid):
        name = row["label"]
        if not re.fullmatch("[A-Za-z0-9_][A-Za-z0-9_.-]{0,15}", name):
            raise ValueError("untrusted label")
        profile = config(family, mode, slot)
        if row["profile"] != profile or Path(row["task"]).name != row["task"]:
            raise ValueError("grid mismatch")
        task = plan / row["task"]
        if task_digest(task) != row["digest"] or (task / "DIGEST").read_text().strip() != row["digest"]:
            raise ValueError("changed task")
        for fn in ("grid.js", "arena_core.py", "qualify.py"):
            if (task / "environment/sim" / fn).read_bytes() != (HERE / fn).read_bytes():
                raise ValueError("qualification adapter mismatch")
        if (task / "tests/check_seal.py").read_bytes() != (HERE / "check_seal.py").read_bytes():
            raise ValueError("qualification verifier mismatch")
        job = jobs / f"{family}-{name}"
        stats = read(job / "result.json")["stats"]
        if stats["n_retries"] or stats["n_completed_trials"] != 1:
            raise ValueError("incomplete or repeated trial")
        (trial,) = job.glob(row["task"] + "__*")
        result = read(trial / "result.json")
        cfg = result["config"]
        agent = cfg["agent"]
        requested = read(plan / (name + ".json"))["agents"][0]
        if (
            Path(cfg["task"]["path"]).resolve() != task.resolve()
            or agent["name"] != requested["name"]
            or agent["model_name"] != requested["model_name"]
            or agent["kwargs"] != requested.get("kwargs", {})
        ):
            raise ValueError("unexpected agent configuration")
        root = trial / "artifacts/data"
        accepted = verify(root, profile)
        lock = read(trial / "lock.json")
        if (
            lock["task"]["digest"] != row["digest"]
            or lock["task"]["name"] != row["task"]
            or lock.get("timeout_multiplier", 1) != 1
            or lock.get("agent_timeout_multiplier") not in (None, 1)
            or lock.get("source_trial")
            or lock["agent"].get("resume_trajectory")
            or any(
                lock["agent"].get(k) is not None
                for k in ("override_timeout_sec", "max_timeout_sec", "load_trajectory")
            )
        ):
            raise ValueError("task lock or development budget changed")
        meta = read(root / "final.json")
        started = read(root / "start.json")["utc"]
        ended = read(root / "end.json")
        validation = read(trial / "verifier/metrics.json")
        resources = read(trial / "verifier/reward.json")
        if (
            not validation["result_valid"]
            or validation["accepted"] != accepted
            or not resources["result_valid"]
            or resources.get("limits_violation_observed") != 0
            or resources.get("resource_monitor_missing") != 0
        ):
            raise ValueError(f"qualification verifier or resources failed for {name}")
        if (
            ended["trial"] != trial.name
            or ended["ended"] < started
            or accepted
            and not -1 <= (root / "accepted.json").stat().st_mtime - started <= 1800
        ):
            raise ValueError("invalid submission time or trial")
        if ended["exception"] not in (None, "AgentTimeoutError"):
            raise ValueError("agent infrastructure failed")
        sealed = None
        receipt = meta["receipt"] or {}
        if accepted:
            sealed = read(root / "sealed.json")
            check(sealed["bundle"], mode)
        info = dict(
            label=name,
            profile=profile,
            model=agent["model_name"],
            agent=agent["name"],
            effort=agent["kwargs"].get("reasoning_effort"),
            task_digest=row["digest"],
            trial=trial.name,
            renderer=meta["renderer"],
            sha256=receipt.get("sha256"),
            version=receipt.get("version"),
            mode=sealed["bundle"]["manifest.json"]["mode"] if accepted else None,
            locked=meta["locked"],
            exception=ended["exception"],
            wall_s=round(ended["ended"] - started, 3),
            accepted_s=round((root / "accepted.json").stat().st_mtime - started, 3)
            if accepted
            else None,
            **summarise(root / "practice.jsonl"),
        )
        entrants.append(info)
        data.append(sealed)
    roster.mkdir(parents=True, exist_ok=False, mode=0o700)
    for i, raw in enumerate(data):
        if raw is not None:
            save(roster / f"{i}.json", raw)
    save(
        roster / "roster.json",
        dict(protocol=PROTOCOL, family=family, mode=mode, engine=engine_hash(), entries=entrants),
    )
    return entrants


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for name in ("plan", "jobs", "roster"):
        ap.add_argument(name, type=Path)
    for row in collect(**vars(ap.parse_args())):
        print(row["label"], row["version"], row["mode"], row["exception"])
