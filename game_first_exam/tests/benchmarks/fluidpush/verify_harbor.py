"""Run all oracle matches and one losing control without calling a model."""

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

CONTROL = "fluidpush-glade-i01-standard"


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
        print(f"{name}  score {score}  {final['steps']} ticks")
    if seen != expected:
        raise ValueError(f"Unexpected or missing tasks: {expected ^ seen}")


def main():
    jobs = ROOT / "jobs"
    jobs.mkdir(exist_ok=True)
    batch = Path(tempfile.mkdtemp(prefix="fluidpush-", dir=jobs))
    suite, plans = load_suite("fluidpush")

    def run(label, args, expected, score):
        concurrency = int(os.environ.get("GAME_ORACLE_WORKERS", "1"))
        subprocess.run(["harbor", "run", *args, "--n-concurrent", str(concurrency), "-c", "configs/harbor/oracle.json",
                        "--plugin", "game_harbor:GameRecords", "--jobs-dir", str(batch),
                        "--job-name", label, "-y"], cwd=ROOT, env={**os.environ, "GAME_NETWORK": "restricted"}, check=True)
        verify(batch / label, expected, score)

    run("wins", ["--game-suite", "fluidpush", "--standard"], {row["name"] for row in suite["tasks"]}, 1)

    # Replace only the staged oracle. The original task and scenario stay fixed.
    rows = [row for row in suite["tasks"] if row["name"] == CONTROL]
    config = prepare(suite, plans, rows, batch / "control.json", network="restricted")
    task = Path(json.loads(config.read_text())["tasks"][0]["path"])
    shutil.copyfile(Path(__file__).with_name("loss.py"), task / "solution/solve.py")
    # Preserve the restricted instructions produced by prepare(). Only the solver changed.
    (task / "DIGEST").write_text(task_conventions.digest(task) + "\n")
    stamp_mtimes.stamp_tree(str(task), full=True)
    run("loss", ["-c", str(config)], {CONTROL}, 0)
    print(f"PASS: 12 wins and one loss. Results in {batch}")


if __name__ == "__main__":
    main()
