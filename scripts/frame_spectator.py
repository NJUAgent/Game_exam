"""Mirror a benchmark's trusted simulator PNGs to a host-only Harbor live directory."""
import asyncio
import base64
import json
import logging
import re
import subprocess
from pathlib import Path

from game_runtime import command


class FrameSpectator:
    benchmarks = ()

    async def on_job_start(self, job):
        self.job_dir = Path(job.job_dir)
        self.directory = self.job_dir / "live"
        self.directory.mkdir(mode=0o700, exist_ok=True)
        self.stop = asyncio.Event()
        self.worker = asyncio.create_task(self._run())

    def _trials(self):
        for benchmark in self.benchmarks:
            for path in self.job_dir.glob(f"{benchmark}-*__*"):
                if not path.is_dir() or not (path / "config.json").is_file():
                    continue
                try:
                    task = json.loads((path / "lock.json").read_text())["task"]["name"].rsplit("/", 1)[-1]
                except FileNotFoundError:
                    # Older jobs or trials that have not yet written their native lock.
                    task = path.name.rsplit("__", 1)[0]
                except (OSError, ValueError, KeyError, TypeError, AttributeError):
                    continue
                if task.startswith(f"{benchmark}-") and task.endswith("-standard"):
                    yield path

    def _save_frame(self, trial, frame):
        if not frame.startswith(b"\x89PNG\r\n\x1a\n") or not frame.endswith(b"\0\0\0\0IEND\xaeB`\x82"):
            return  # The recorder may still be writing this frame.
        target = self.directory / f"{trial}.png"
        if target.is_file() and target.read_bytes() == frame:
            return
        temporary = target.with_suffix(".tmp")
        temporary.write_bytes(frame)
        temporary.replace(target)

    def _sample(self):
        trials = {f"{path.name.lower()}__env": path.name for path in self._trials()}
        if not trials:
            return
        fmt = '{{.ID}}\t{{.Label "com.docker.compose.project"}}'
        containers = command(["docker", "ps", "--no-trunc", "--filter",
                              "label=com.docker.compose.service=sim", "--format", fmt])
        for line in containers.splitlines():
            container, _, project = line.partition("\t")
            if not re.fullmatch(r"[0-9a-f]{64}", container) or project not in trials:
                continue
            trial = trials[project]
            try:
                raw = command(["docker", "exec", container, "base64", "-w0", "/data/replay.last.png"])
                self._save_frame(trial, base64.b64decode(raw, validate=True))
            except (subprocess.SubprocessError, ValueError):
                continue  # The snapshot may not exist yet or Harbor may have removed the container.

    async def _run(self):
        while not self.stop.is_set():
            try:
                await asyncio.to_thread(self._sample)
            except (OSError, subprocess.SubprocessError, ValueError):
                logging.getLogger(__name__).warning("Could not collect game spectator snapshots")
            try:
                await asyncio.wait_for(self.stop.wait(), timeout=0.5)
            except TimeoutError:
                pass

    async def on_job_end(self, job_result):
        # Wait for the active read before sealing from Harbor's collected artifacts.
        self.stop.set()
        await self.worker
        for trial in self._trials():
            try:
                artifacts = trial / "artifacts/data"
                self._save_frame(trial.name, (artifacts / "replay.last.png").read_bytes())
            except FileNotFoundError:
                continue
            except (OSError, ValueError):
                logging.getLogger(__name__).warning("Could not collect a final game spectator snapshot")
