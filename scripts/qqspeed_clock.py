"""Bridge Harbor's native agent timing into the trial's trusted program service."""

import asyncio
import json
import sys
from pathlib import Path

PLUGIN = "qqspeed_clock:QQSpeedClock"


async def publish(event, name, record):
    task = Path(event.config.task.path)
    if not (task / "tests/instance.json").is_file():
        return
    if (
        json.loads((task / "tests/instance.json").read_text()).get("program_protocol")
        != "qqspeed-program/1.0"
    ):
        return
    project = event.trial_name.lower() + "__env"
    lookup = await asyncio.create_subprocess_exec(
        "docker",
        "ps",
        "-q",
        "--filter",
        "label=com.docker.compose.project=" + project,
        "--filter",
        "label=com.docker.compose.service=sim",
        stdout=asyncio.subprocess.PIPE,
    )
    stdout, _ = await lookup.communicate()
    ids = stdout.decode().split()
    if lookup.returncode or len(ids) != 1:
        raise RuntimeError("program trial service lookup failed")
    proc = await asyncio.create_subprocess_exec(
        "docker",
        "exec",
        "-i",
        ids[0],
        "python3",
        "-c",
        "import os,sys; from pathlib import Path; p=Path(sys.argv[1]); "
        "q=p.with_suffix('.tmp'); q.write_bytes(sys.stdin.buffer.read()); os.replace(q,p)",
        "/data/" + name + ".json",
        stdin=asyncio.subprocess.PIPE,
    )
    await proc.communicate(json.dumps(record).encode())
    if proc.returncode:
        raise RuntimeError("program trial clock write failed")


class QQSpeedClock:
    async def on_job_start(self, job):
        import game_network
        from game_run_status import validate_request
        from task_conventions import task_toml

        config = job.config
        paths = [entry.path for entry in config.tasks]
        if not paths or not all(paths) or config.datasets or config.environment.import_path != game_network.DOCKER_ENV:
            raise ValueError("QQSpeed requires local GameDocker tasks")
        validate_request(config, paths)
        game_network.validate_run(config)
        for task in paths:
            game_network.validate(task, task_toml(task))
        agent = config.agents[0]
        if (config.timeout_multiplier != 1 or config.agent_timeout_multiplier not in (None, 1)
                or agent.override_timeout_sec is not None or agent.max_timeout_sec is not None
                or agent.resume_trajectory or agent.load_trajectory is not None):
            raise ValueError("QQSpeed requires a fresh, unmodified development window")
        self.directory = Path(job.job_dir).resolve()
        job.on_agent_started(self.start)
        job.on_agent_ended(self.end)

    async def start(self, event):
        await publish(event, "start", {"utc": event.timestamp.timestamp()})

    async def end(self, event):
        timing = event.result.agent_execution
        if timing is None or timing.finished_at is None:
            return
        # Harbor emits AGENT_END inline from the agent phase's finally block,
        # before it records AgentTimeoutError / NonZeroAgentExitCodeError on the result.
        fault = sys.exc_info()[0]
        await publish(
            event,
            "end",
            {
                "trial": event.trial_name,
                "started": timing.started_at.timestamp(),
                "ended": timing.finished_at.timestamp(),
                "exception": fault.__name__ if fault else None,
            },
        )

    async def on_job_end(self, job_result):
        # Only trusted, already recorded trajectories are rendered here.
        import os
        import subprocess

        root = Path(__file__).resolve().parents[1]
        renderer = root / "game_first_exam/benchmarks/qqspeed/replay.py"
        for path in sorted(
            self.directory.glob("qqspeed-*__*/artifacts/data/recording.json")
        ):
            info = json.loads(path.read_text())
            if info.get("mp4") != "pending":
                continue
            try:
                args = [sys.executable, str(renderer), str(path.parent), "--video"]
                if os.getenv("QQSPEED_GPU") == "1":
                    args.append("--gpu")
                await asyncio.to_thread(subprocess.run, args, check=True)
            except Exception as exc:
                (path.parent / "video-error.txt").write_text(str(exc))
