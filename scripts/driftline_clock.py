"""Bridge Harbor's native agent timing into the trial's trusted program service."""

import asyncio
import json
import sys
from pathlib import Path

PROGRAM = "driftline-program/1.1"
PLUGIN = "driftline_clock:DriftlineClock"


async def container_id(project, service):
    lookup = await asyncio.create_subprocess_exec(
        "docker",
        "ps",
        "-q",
        "--filter",
        "label=com.docker.compose.project=" + project,
        "--filter",
        "label=com.docker.compose.service=" + service,
        stdout=asyncio.subprocess.PIPE,
    )
    stdout, _ = await lookup.communicate()
    ids = stdout.decode().split()
    if lookup.returncode or len(ids) != 1:
        raise RuntimeError(f"program trial service lookup failed for {service}")
    return ids[0]


async def publish(event, name, record):
    task = Path(event.config.task.path)
    if not (task / "tests/instance.json").is_file():
        return
    if (
        json.loads((task / "tests/instance.json").read_text()).get("program_protocol")
        != PROGRAM
    ):
        return
    project = event.trial_name.lower() + "__env"
    sim = await container_id(project, "sim")
    proc = await asyncio.create_subprocess_exec(
        "docker",
        "exec",
        "-i",
        sim,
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
    return project


class DriftlineClock:
    async def on_job_start(self, job):
        if (
            job.config.n_samples != 1
            or job.config.retry.max_retries != 0
            or job.config.is_regrade
        ):
            raise ValueError(
                "Driftline requires one attempt without retry or regrading"
            )
        from game_instructions import agent_instruction_record
        from task_conventions import task_toml

        for item in job.config.tasks:
            task = Path(item.path)
            config = task_toml(task)
            if config["metadata"].get("protocol") != PROGRAM:
                continue
            for agent in job.config.agents:
                record = agent_instruction_record(task, config, agent)
                if record["agent_type"] not in ("", "coding"):
                    raise ValueError("Driftline requires a coding agent")
        self.directory = Path(job.job_dir).resolve()
        job.on_agent_started(self.start)
        job.on_agent_ended(self.end)

    async def start(self, event):
        await publish(event, "start", {"utc": event.timestamp.timestamp()})

    async def end(self, event):
        timing = event.result.agent_execution
        if timing is None or timing.finished_at is None:
            return
        # Harbor 0.31 emits AGENT_END inline from the agent phase's finally block,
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
        from driftline_gallery import gallery, render_movies
        from driftline_leaderboard import write_totals

        try:
            write_totals(self.directory)
        except (ValueError, KeyError, TypeError, OSError, ArithmeticError) as exc:
            (self.directory / "driftline-score-error.txt").write_text(str(exc))

        try:
            await asyncio.to_thread(gallery, self.directory.parent, self.directory)
            await asyncio.to_thread(render_movies, self.directory)
        except Exception as exc:  # noqa: BLE001 - optional export must not invalidate a trial
            (self.directory / "driftline-render-error.txt").write_text(str(exc))
