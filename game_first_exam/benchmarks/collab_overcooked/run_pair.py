"""Bind a Harbor Codex profile to both native seats of this suite only."""
import argparse
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def pair(config):
    agents = config.get("agents", [])
    if len(agents) != 1 or agents[0].get("name") != "codex" or "import_path" in agents[0]:
        raise ValueError("Supply one Harbor Codex profile")
    agent = dict(agents[0])
    del agent["name"]
    agent["import_path"] = "collab_codex:PairedCodex"
    return {**config, "agents": [agent]}


def check_role_limits(root):
    """Both isolated seats must match the resource view served by the kitchen."""
    tasks = root / "game_first_exam/tasks/collab-overcooked"
    expected = {"cpus": 1, "memory_gb": 1, "pids": 128}
    for task in tasks.glob("*/task.toml"):
        limits = task.parent / "environment/rcb_monitor/limits.json"
        caps = json.loads(limits.read_bytes())["caps"]
        if any(caps.get(seat) != expected for seat in ("chef", "assistant")):
            raise ValueError(f"Unexpected kitchen seat limits in {limits}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("--job-name", required=True)
    parser.add_argument("-i", "--include", action="append", default=[])
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    if not args.list and not os.environ.get("COLLAB_API_KEY", "").strip():
        parser.error("Set COLLAB_API_KEY for the isolated similarity service")
    env = os.environ.copy()
    home = Path(__file__).resolve().parent
    check_role_limits(home.parents[2])
    env["PYTHONPATH"] = os.pathsep.join([str(home), env.get("PYTHONPATH", "")])
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / "profile.json"
        output.write_text(json.dumps(pair(json.loads(args.profile.read_bytes()))))
        command = ["harbor", "run", "--game-suite", "collab-overcooked-exam", "--standard",
                   "-c", str(output), "--plugin", "game_harbor:GameRecords", "--job-name", args.job_name]
        for name in args.include:
            command.extend(["-i", name])
        if args.list:
            command.append("--list")
        subprocess.run(command, check=True, cwd=home.parents[2], env=env)


if __name__ == "__main__":
    main()
