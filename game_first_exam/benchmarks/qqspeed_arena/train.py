"""Start four native Harbor jobs for a previously prepared, private grid."""

import argparse
import concurrent.futures
import os
from pathlib import Path
import subprocess
from prepare import ROOT, validate_plan
from match import read


def train(plan, jobs, harbor):
    grid = validate_plan(plan)
    if len(grid) != 4 or len({r["label"] for r in grid}) != 4:
        raise ValueError("four different agents required")
    jobs = jobs.resolve()
    rows = []
    for row in grid:
        label = row["label"]
        family = row["profile"]["family"]
        cfg = plan / (label + ".json")
        config = read(cfg)
        if (
            len(config["agents"]) != 1
            or len(config["tasks"]) != 1
            or config["n_samples"] != 1
            or config["retry"]["max_retries"]
            or Path(config["tasks"][0]["path"]).resolve() != (plan / row["task"]).resolve()
        ):
            raise ValueError("check the frozen qualification task")
        rows.append((cfg.resolve(), family + "-" + label))
    # Prevent a second paid launch even if a different jobs path is supplied.
    if jobs.exists():
        raise FileExistsError(jobs)
    (plan / "training-started").mkdir(mode=0o700)
    jobs.mkdir(exist_ok=False, parents=True, mode=0o700)
    env = dict(os.environ, PYTHONPATH=str(ROOT / "scripts") + os.pathsep + os.getenv("PYTHONPATH", ""))

    def run(row):
        cfg, name = row
        with (jobs / (name + ".log")).open("xb") as fp:
            p = subprocess.run(
                [
                    harbor,
                    "run",
                    "-c",
                    str(cfg),
                    "--jobs-dir",
                    str(jobs),
                    "--job-name",
                    name,
                    "--plugin",
                    "game_network:AgentNetwork",
                    "--plugin",
                    "game_instructions:InstructionGuard",
                    "--plugin",
                    "qqspeed_clock:QQSpeedClock",
                    "-y",
                ],
                cwd=ROOT,
                env=env,
                stdout=fp,
                stderr=subprocess.STDOUT,
            )
        return p.returncode

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        codes = list(pool.map(run, rows))
    if any(codes):
        raise RuntimeError("Check Harbor logs, never retry a completed entrant automatically.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("plan", type=Path)
    ap.add_argument("jobs", type=Path)
    ap.add_argument("--harbor", default="harbor")
    train(**vars(ap.parse_args()))
