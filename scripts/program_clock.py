"""Record the program clock and bind collected evidence before separate verification."""

import asyncio
import hashlib
import json
import sys
from pathlib import Path

MONITOR_ARTIFACT = {"source": "/var/rcb-monitor/", "service": "rcb_monitor"}
MONITOR_DIR = Path("artifacts") / MONITOR_ARTIFACT["source"].lstrip("/")
RECEIPT = "rts-monitor.json"


def is_program(event):
    instance = Path(event.config.task.path) / "tests/instance.json"
    return (instance.is_file()
            and json.loads(instance.read_bytes()).get("program_protocol") == "rts-arena-program/1.0")


def monitor_binding(trial, job_id, trial_id):
    """Identify the exact RCB files collected with this simulator submission."""
    artifacts = trial / "artifacts"
    monitor = trial / MONITOR_DIR
    files = [artifacts / "data/entry.json"]
    files.extend(monitor / name for name in ("meta.json", "summary.json", "events.jsonl", "samples.jsonl"))
    return {
        "job_id": str(job_id), "trial_id": str(trial_id), "trial": trial.name,
        "sha256": {str(p.relative_to(artifacts)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
    }


async def publish(event, name, record):
    if not is_program(event):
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


class ProgramClock:
    async def on_job_start(self, job):
        job.on_agent_started(self.start)
        job.on_agent_ended(self.end)
        job.on_verification_started(self.bind_monitor)

    async def bind_monitor(self, event):
        # Single-step Harbor has collected both sidecars and stopped the agent
        # environment. Keep this receipt on the host, outside all artifact mounts.
        if not is_program(event):
            return
        trial = event.config.trials_dir / event.trial_name
        try:
            binding = monitor_binding(trial, event.config.job_id, event.trial_id)
        except FileNotFoundError:
            # Let the verifier diagnose missing evidence and retain the native score.
            return
        with (trial / RECEIPT).open("x") as receipt:
            json.dump(binding, receipt, indent=2)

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
                "trial_id": str(event.trial_id),
                "started": timing.started_at.timestamp(),
                "ended": timing.finished_at.timestamp(),
                "exception": fault.__name__ if fault else None,
            },
        )

    async def on_job_end(self, job_result):
        pass
