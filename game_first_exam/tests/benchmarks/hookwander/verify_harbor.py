"""Check all Wander reference routes and one idle control in isolated Harbor jobs."""

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts"))

import stamp_mtimes
import task_conventions
from game_offline import verify_isolation
from game_run_status import check_report
from prepare_games import load_suite, prepare

SUITE = "hookwander"
TASKS = ROOT / "game_first_exam/tasks" / SUITE


def read(path):
    return json.loads(path.read_bytes())


def verify_recording(data, final, idle):
    events = [json.loads(line) for line in (data / "episode.jsonl").read_text().splitlines()]
    actions = [event for event in events if event["event"] == "step"]
    if not actions or events[0]["event"] != "start" or events[-1] != dict(final, event="final"):
        raise ValueError(f"Missing actions or inconsistent final event in {data}")
    if ([event["step"] for event in actions] != list(range(1, final["steps"] + 1))
            or not math.isclose(math.fsum(event["reward"] for event in actions), final["return"], abs_tol=1e-8)):
        raise ValueError(f"Inconsistent steps or reward sum in {data}")
    if idle and any(event["action"] != "0 0 - 60" for event in actions):
        raise ValueError(f"Non-idle action in the control at {data}")

    recording = read(data / "recording.json")
    if recording["render_error"] or recording["video_source"] != "live":
        raise ValueError(f"Live recording failed in {data}")
    # The recorder writes one video track. Its MP4 sample-size box counts
    # the opening frame and one frame per accepted input.
    movie = (data / "replay.mp4").read_bytes()
    table = movie.rfind(b"stsz")
    if table < 0 or int.from_bytes(movie[table + 12:table + 16], "big") != len(actions) + 1:
        raise ValueError(f"Replay length differs from the action log in {data}")
    if not (data / "replay.last.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
        raise ValueError(f"Missing final frame in {data}")


def verify(job, expected, score):
    if check_report([job]):
        raise ValueError(f"Incomplete GameRecords report in {job}")
    report = read(job / "game-report/summary.json")
    if (report["harbor_version"] != "0.31.0" or report["agent"] != "oracle"
            or not report["images_complete"] or not report["instructions_complete"]
            or not report["require_isolation"]):
        raise ValueError(f"Unexpected run settings or incomplete provenance in {job}")

    seen = set()
    for row in report["trials"]:
        name = row["task"]
        if name not in expected or name in seen:
            raise ValueError(f"Unexpected or duplicate task {name}")
        seen.add(name)
        trial = job / row["trial"]
        network = row["network"]
        if (network["agent"] != {"network_mode": "allowlist", "allowed_hosts": ["sim"]}
                or network["verifier"] != {"network_mode": "no-network", "allowed_hosts": []}
                or not verify_isolation(TASKS / name, network["isolation"], network["agent"])):
            raise ValueError(f"Unexpected controller or verifier network for {name}")

        reward = read(trial / "verifier/reward.json")
        final = read(trial / "artifacts/data/final.json")
        if (not row["evidence_complete"] or not row["score_valid"] or not reward["result_valid"]
                or row["exception"] or row["invalid_actions"]
                or any(reward[key] for key in ("resource_monitor_missing", "limits_violation_observed",
                                               "resource_limit_exceeded"))):
            raise ValueError(f"Invalid evidence or resource record for {name}")
        if (final["reason"] != ("policy_stop" if score else "step_limit")
                or row["primary_metric"] != "checkpoint_share"
                or row["primary_score"] != score or reward["primary_score"] != score
                or final["metrics"]["checkpoint_share"] != score
                or reward["success"] != score or final["success"] != bool(score)):
            raise ValueError(f"Unexpected checkpoint score or ending for {name}")
        verify_recording(trial / "artifacts/data", final, idle=score == 0)
        print(f"{name}  score {score}  {final['steps']} decisions")
    if seen != expected:
        raise ValueError(f"Missing tasks {expected - seen}")


def run(batch, label, args, expected, score):
    workers = int(os.environ.get("GAME_ORACLE_WORKERS", "1"))
    subprocess.run([
        "harbor", "run", *args, "--n-concurrent", str(workers), "-c", "configs/harbor/oracle.json",
        "--plugin", "game_harbor:GameRecords", "--jobs-dir", str(batch), "--job-name", label, "-y",
    ], cwd=ROOT, env={**os.environ, "GAME_NETWORK": "restricted"}, check=True)
    verify(batch / label, expected, score)


def run_control(batch, suite, plans):
    first = suite["tasks"][0]
    config = prepare(suite, plans, [first], batch / "control.json", network="restricted")
    task = Path(read(config)["tasks"][0]["path"])
    shutil.copyfile(Path(__file__).with_name("loss.py"), task / "solution/solve.py")
    # The offline instructions were frozen during staging. Only the solver changed.
    (task / "DIGEST").write_text(task_conventions.digest(task) + "\n")
    stamp_mtimes.stamp_tree(str(task), full=True)
    run(batch, "loss", ["-c", str(config)], {first["name"]}, 0)


def main():
    suite, plans = load_suite(SUITE)
    expected = {row["name"] for row in suite["tasks"]}
    jobs = ROOT / "jobs"
    jobs.mkdir(exist_ok=True)
    batch = Path(tempfile.mkdtemp(prefix="hookwander-", dir=jobs))
    print(f"Results in {batch}", flush=True)
    run(batch, "wins", ["--game-suite", SUITE, "--standard"], expected, 1)
    run_control(batch, suite, plans)
    print(f"PASS: {len(expected)} reference routes and one idle control. Results in {batch}")


if __name__ == "__main__":
    main()
