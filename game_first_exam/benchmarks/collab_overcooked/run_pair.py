"""Bind one Harbor profile to both native seats of this suite only."""
import argparse
import json
import sys
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def pair(config):
    agents = config.get("agents", [])
    if len(agents) == 1 and agents[0].get("import_path") == "agents.direct.agent:DirectModelAgent":
        from agents.common.model import provider
        agent = dict(agents[0])
        if agent.get("name") or agent.get("kwargs", {}).get("input_mode") != "text":
            raise ValueError("Use one text-only direct profile")
        host, _ = provider(agent["model_name"])
        agent.update(import_path="collab_direct:PairedDirect", extra_allowed_hosts=[host])
        return {**config, "agents": [agent]}
    if len(agents) != 1 or agents[0].get("name") != "codex" or "import_path" in agents[0]:
        raise ValueError("Supply one Harbor Codex profile")
    agent = dict(agents[0])
    agent["kwargs"] = {**agent.get("kwargs", {}), "skip_install": True}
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
    sys.path.insert(0, str(home.parents[2] / "scripts"))
    check_role_limits(home.parents[2])
    env["PYTHONPATH"] = os.pathsep.join([str(home), str(home.parents[2] / "scripts"), env.get("PYTHONPATH", "")])
    with TemporaryDirectory() as tmp:
        output = Path(tmp) / "profile.json"
        profile = pair(json.loads(args.profile.read_bytes()))
        if not args.list:
            from urllib.parse import urlsplit
            from game_network import check_agent_hosts
            endpoint = urlsplit(os.environ.get("COLLAB_EMBEDDING_BASE_URL") or "https://api.openai.com/v1")
            hosts = profile["agents"][0].get("extra_allowed_hosts", [])
            check_agent_hosts(hosts)
            if (endpoint.scheme != "https" or endpoint.username or endpoint.password
                    or endpoint.port not in (None, 443) or hosts != [endpoint.hostname]):
                parser.error("Use one approved HTTPS host for both the agent and native embeddings")
        output.write_text(json.dumps(profile))
        command = ["harbor", "run", "--game-suite", "collab-overcooked-exam", "--standard",
                   "-c", str(output), "--plugin", "game_harbor:GameRecords", "--job-name", args.job_name]
        for name in args.include:
            command.extend(["-i", name])
        if args.list:
            command.append("--list")
        subprocess.run(command, check=True, cwd=home.parents[2], env=env)


if __name__ == "__main__":
    main()
