"""Harbor entry for an externally operated, local game window. No inference connection."""
import asyncio
from contextlib import AsyncExitStack, asynccontextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time
import tempfile
from typing import Literal

from harbor.agents.base import BaseAgent
from harbor.agents.options import AgentOptions
from harbor.environments.docker.docker import DockerEnvironment
from harbor.models.job.lock import TrialLock
from harbor.models.task.task import Task
from harbor.models.trial.config import TrialConfig
from harbor.publisher.packager import Packager

from game_agent_config import effective_agent_id
from game_evidence import validate_settings
from game_exams import load_exam
from game_instructions import agent_instruction_record

HERE = Path(__file__).resolve().parent
MAX_FRAME = 8 * 1024 * 1024


class ViewerOptions(AgentOptions):
    interface: Literal["canvas"]
    operator: Literal["external", "window-test"] = "external"


@asynccontextmanager
async def child(argv, **kwargs):
    proc = await asyncio.create_subprocess_exec(*argv, stdin=asyncio.subprocess.PIPE,
                                                stdout=asyncio.subprocess.PIPE, **kwargs)
    try:
        yield proc
    finally:
        if proc.stdin:
            proc.stdin.close()
        if proc.returncode is None:
            try:
                await asyncio.wait_for(proc.wait(), timeout=2)
            except TimeoutError:
                proc.kill()
                await proc.wait()


async def exchange(source, destination, limit, timeout):
    async with asyncio.timeout(timeout):
        data = await source.stdout.readline()
        if not data.endswith(b"\n") or len(data) > limit:
            raise RuntimeError("Viewer stream closed or exceeded the message limit")
        destination.stdin.write(data)
        await destination.stdin.drain()
        return data


async def session(environment, instruction, profile, operator, logs):
    # Use the same Compose main resolution as game_docker.py. Harbor exec() has no
    # bidirectional stdin. Keep one fixed process, without ports or host mounts.
    container = await environment._platform._resolve_service_container("main")
    user = environment.default_user
    uid = ["--user", str(user)] if user is not None else []
    command = environment._engine_cmd("exec", "-i", *uid, container, "python3", "-u", "-B",
                                      "/app/output/gen.py", profile, operator, str(logs))
    # No model keys, proxy variables or Docker access settings in the UI process.
    desktop = {k: os.environ[k] for k in ("HOME", "PATH", "LANG", "TMPDIR", "DISPLAY",
                                         "XAUTHORITY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR") if k in os.environ}
    # Relocatable Python distributions can look for Tcl scripts under the venv.
    for prefix in ("tcl", "tk"):
        path = Path(sys.base_prefix) / "lib" / (prefix + "8.6")
        if (path / ("init.tcl" if prefix == "tcl" else "tk.tcl")).is_file():
            desktop[prefix.upper() + "_LIBRARY"] = str(path)
    async with AsyncExitStack() as stack:
        ui = await stack.enter_async_context(child(
            [sys.executable, "-I", "-B", str(HERE / "window.py")], env=desktop, limit=4096))
        ui.stdin.write(json.dumps({"instruction": instruction}).encode() + b"\n")
        await ui.stdin.drain()
        game = await stack.enter_async_context(child(command, limit=MAX_FRAME))
        sent = None
        samples = {"refresh": [], "input": []}
        while True:
            packet = await exchange(game, ui, MAX_FRAME, 150 if sent is None else 45)
            if b'"end"' in packet:
                break
            if sent is not None:
                samples[kind].append((time.monotonic() - sent) * 1000)
            command = await exchange(ui, game, 4096, 30)
            sent = time.monotonic()
            kind = "input" if "action" in json.loads(command) else "refresh"
        async with asyncio.timeout(5):
            if await game.wait() or await ui.wait():
                raise RuntimeError("Viewer exited unsuccessfully")
        summary = json.loads(packet)["end"]
        for name, times in samples.items():
            if times:
                summary[name + "_roundtrip_mean_ms"] = round(sum(times) / len(times), 2)
        return summary


class ViewerAgent(BaseAgent):
    options_model = ViewerOptions

    @staticmethod
    def name():
        return "cua-viewer"

    def version(self):
        return "1.0.2"

    async def setup(self, environment):
        if self.model_name:
            raise ValueError("The desktop operator is external. Omit model_name.")
        if not isinstance(environment, DockerEnvironment):
            raise ValueError("The game window requires a local Harbor Docker environment")
        exam = load_exam(environment.environment_dir.parent)
        # Harbor writes both host-side trial records before setup. Its Task strips
        # canaries and appends files then inline text, just like --show-instruction.
        paths = environment.trial_paths
        trial = TrialConfig.model_validate_json(paths.config_path.read_bytes())
        lock = TrialLock.model_validate_json(paths.lock_path.read_bytes())
        if (lock.task.type != "local" or not lock.task.path or trial.task.path != lock.task.path
                or lock.task.path.resolve() != exam.path.resolve()
                or lock.task.digest != "sha256:" + Packager.compute_content_hash(exam.path)[0]
                or trial.agent != lock.agent or effective_agent_id(trial.agent) != self.import_path()
                or trial.agent.kwargs.get("interface") != self.options.interface):
            raise ValueError("Viewer Exam or Agent differs from the Harbor trial lock")
        agent_instruction_record(exam.path, exam.config, trial.agent)
        validate_settings(trial, lock)  # Includes source, order and digest of every addition.
        native = Task(exam.path, extra_instruction_paths=trial.extra_instruction_paths,
                      extra_instructions=trial.extra_instructions)
        self.instruction_sha = hashlib.sha256(native.instruction.encode()).hexdigest()
        self.profile = exam.instance["observation_profile"]
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copyfile(HERE / "bridge.py", Path(tmp) / "gen.py")
            shutil.copyfile(HERE / "tools.py", Path(tmp) / "tools.py")
            await environment.upload_dir(Path(tmp), "/app/output")

    async def run(self, instruction, environment, context):
        if hashlib.sha256(instruction.encode()).hexdigest() != self.instruction_sha:
            raise ValueError("Viewer instruction differs from the locked Harbor task instruction")
        meta = dict(operator=self.options.operator, operator_verified=False,
                    harbor_instruction_sha256=self.instruction_sha,
                    window_sha256=hashlib.sha256((HERE / "window.py").read_bytes()).hexdigest())
        context.metadata = {**(context.metadata or {}), "viewer": meta}
        result = await session(environment, instruction, self.profile, self.options.operator,
                               self.environment_logs_dir)
        context.metadata["viewer"].update(result)
        context.metadata["agent_stop_reason"] = result.get("reason")
