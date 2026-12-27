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

CONTROL = "hillclimb-meadow-i01-standard"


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
        events = [json.loads(line) for line in (data / "episode.jsonl").read_text().splitlines()]
        if (events[0]["event"] != "start" or events[-1] != {"event": "final", **final}
                or len(events) != final["steps"] + 2
                or any(event["event"] != "step" or event["step"] != i
                       for i, event in enumerate(events[1:-1], start=1))):
            raise ValueError(f"Inconsistent episode log for {name}")
        reason = "policy_stop" if score else "step_limit"
        if (final["reason"] != reason or final["metrics"]["win"] != score
                or reward["result_valid"] != 1 or reward["primary_score"] != score
                or any(reward[k] for k in ("infra_error", "sim_error", "environment_error"))):
            raise ValueError(f"Unexpected result for {name}")
        if recording["render_error"] or not (data / "replay.mp4").stat().st_size:
            raise ValueError(f"Recording failed for {name}")
        print(f"{name}  score {score}  {final['steps']} decisions  {final['metrics']['ticks']} ticks")
    if seen != expected:
        raise ValueError(f"Unexpected or missing tasks: {expected ^ seen}")


def main():
    jobs = ROOT / "jobs"
    jobs.mkdir(exist_ok=True)
    batch = Path(tempfile.mkdtemp(prefix="hillclimb-", dir=jobs))
    suite, plans = load_suite("hillclimb")

    def run(label, args, expected, score):
        concurrency = int(os.environ.get("GAME_ORACLE_WORKERS", "1"))
        subprocess.run(["harbor", "run", *args, "--n-concurrent", str(concurrency), "-c", "configs/harbor/oracle.json",
                        "--plugin", "game_harbor:GameRecords", "--jobs-dir", str(batch),
                        "--job-name", label, "-y"], cwd=ROOT, check=True)
        verify(batch / label, expected, score)

    run("wins", ["--game-suite", "hillclimb", "--standard"], {row["name"] for row in suite["tasks"]}, 1)

    # Replace only the staged oracle. The original task and scenario stay fixed.
    rows = [row for row in suite["tasks"] if row["name"] == CONTROL]
    config = prepare(suite, plans, rows, batch / "control.json")
    task = Path(json.loads(config.read_text())["tasks"][0]["path"])
    shutil.copyfile(Path(__file__).with_name("loss.py"), task / "solution/solve.py")
    task_conventions.normalize(task)
    stamp_mtimes.stamp_tree(str(task), full=True)
    run("loss", ["-c", str(config)], {CONTROL}, 0)
    print(f"PASS: 9 wins and one loss. Results in {batch}")


if __name__ == "__main__":
    main()
