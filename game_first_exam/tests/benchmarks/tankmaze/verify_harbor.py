"""Run all oracle matches and a losing control per suite without calling a model."""

import json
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
from prepare_games import load_suite, prepare

CONTROLS = {
    "tankmaze": "tankmaze-debut-i01-standard",
    "tankmaze-expansion": "tankmaze-slalom-rookie-i01-standard",
}


def verify(job, expected, score):
    seen = set()
    for path in job.glob("*/result.json"):
        result = json.loads(path.read_text())
        name = result["task_name"].split("/")[-1]
        if result.get("exception_info") or result["agent_info"]["name"] != "oracle" or name in seen:
            raise ValueError(f"Invalid trial {path}")
        seen.add(name)
        data = path.parent / "artifacts/data"
        final = json.loads((data / "final.json").read_text())
        reward = json.loads((path.parent / "verifier/reward.json").read_text())
        recording = json.loads((data / "recording.json").read_text())
        if (final["reason"] not in ("native_terminated", "step_limit") or final["metrics"]["win"] != score
                or reward["result_valid"] != 1 or reward["primary_score"] != score
                or any(reward[k] for k in ("infra_error", "sim_error", "environment_error"))):
            raise ValueError(f"Unexpected result for {name}")
        if recording["render_error"] or not (data / "replay.mp4").stat().st_size:
            raise ValueError(f"Recording failed for {name}")
        print(f"{name}  score {score}  {final['steps']} decisions")
    if seen != expected:
        raise ValueError(f"Unexpected or missing tasks: {expected ^ seen}")


def run(batch, label, args, expected, score):
    concurrency = int(os.environ.get("GAME_ORACLE_WORKERS", "1"))
    subprocess.run([
        "harbor", "run", *args, "--n-concurrent", str(concurrency),
        "-c", "configs/harbor/oracle.json", "--plugin", "game_harbor:GameRecords",
        "--jobs-dir", str(batch), "--job-name", label, "-y",
    ], cwd=ROOT, check=True)
    verify(batch / label, expected, score)


def run_control(batch, name, suite, plans):
    control = CONTROLS[name]
    rows = [row for row in suite["tasks"] if row["name"] == control]
    config = prepare(suite, plans, rows, batch / f"{name}-control.json")
    task = Path(json.loads(config.read_text())["tasks"][0]["path"])
    shutil.copyfile(Path(__file__).with_name("loss.py"), task / "solution/solve.py")
    # Staging already froze the offline instructions. Normalizing again would
    # regenerate the public prompt and invalidate the recorded instruction hash.
    (task / "DIGEST").write_text(task_conventions.digest(task) + "\n")
    stamp_mtimes.stamp_tree(str(task), full=True)
    run(batch, f"{name}-loss", ["-c", str(config)], {control}, 0)


def main():
    jobs = ROOT / "jobs"
    jobs.mkdir(exist_ok=True)
    batch = Path(tempfile.mkdtemp(prefix="tankmaze-", dir=jobs))
    print(f"Results in {batch}", flush=True)
    for name in CONTROLS:
        suite, plans = load_suite(name)
        expected = {row["name"] for row in suite["tasks"]}
        run(batch, name, ["--game-suite", name, "--standard"], expected, 1)
        run_control(batch, name, suite, plans)
    print(f"PASS: 24 wins and two losses. Results in {batch}")


if __name__ == "__main__":
    main()
