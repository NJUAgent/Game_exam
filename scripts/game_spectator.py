"""Export local Jericho snapshots with Harbor and Docker Compose."""
import asyncio
import json
import logging
import re
import subprocess
from pathlib import Path

from game_runtime import command


SNAPSHOT_SCHEMAS = {"jericho": "jericho-live/1.0"}
EVENT_READ = (
    "import sys; f=open('/data/spectator.jsonl','rb'); "
    "f.seek(int(sys.argv[1])); sys.stdout.buffer.write(f.read(262144))"
)


class GameSpectator:
    async def on_job_start(self, job):
        self.job_dir = Path(job.job_dir)
        self.directory = self.job_dir / "live"
        self.directory.mkdir(mode=0o700, exist_ok=True)
        self.stop = asyncio.Event()
        self.worker = asyncio.create_task(self._run())

    def _save(self, trial, raw):
        snapshot = json.loads(raw)
        schema = SNAPSHOT_SCHEMAS.get(trial.split("-", 1)[0])
        if schema is None or not isinstance(snapshot, dict) or snapshot.get("schema") != schema:
            return
        target = self.directory / f"{trial}.json"
        if target.is_file() and target.read_text(encoding="utf-8") == raw:
            return
        temporary = target.with_suffix(".tmp")
        temporary.write_text(raw, encoding="utf-8")
        temporary.replace(target)

    def _trials(self):
        for benchmark in SNAPSHOT_SCHEMAS:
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
            try:
                raw = command(["docker", "exec", container, "cat", "/data/spectator.json"])
                self._save(trials[project], raw)
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                pass  # The snapshot may not exist yet or Harbor may have removed the container.
            self._sample_events(container, trials[project])

    def _sample_events(self, container, trial):
        target = self.directory / f"{trial}.jsonl"
        offset = target.stat().st_size if target.exists() else 0
        try:
            chunk = subprocess.check_output(
                ["docker", "exec", container, "python3", "-c", EVENT_READ, str(offset)],
                stderr=subprocess.DEVNULL, timeout=10,
            )
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            return
        lines, newline, _ = chunk.rpartition(b"\n")
        if newline:
            with target.open("ab") as stream:
                stream.write(lines + newline)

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
            artifact = trial / "artifacts/data/spectator.jsonl"
            if artifact.is_file():
                target = self.directory / f"{trial.name}.jsonl"
                temporary = target.with_suffix(".events.tmp")
                try:
                    temporary.write_bytes(artifact.read_bytes())
                    temporary.replace(target)
                except OSError:
                    logging.getLogger(__name__).warning("Could not collect final Jericho spectator events")
            try:
                self._save(trial.name, (trial / "artifacts/data/spectator.json").read_text(encoding="utf-8"))
            except FileNotFoundError:
                continue
            except (OSError, ValueError):
                logging.getLogger(__name__).warning("Could not collect a final game spectator snapshot")
