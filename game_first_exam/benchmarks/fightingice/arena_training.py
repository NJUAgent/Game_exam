"""Run one native Harbor authoring session with a private sparring socket."""
import asyncio
from base64 import b64decode
from importlib.metadata import version
import json
from math import ceil
from pathlib import Path
import shutil
import subprocess
from threading import Lock
import time

from arena_client import LIMIT, REQUEST_LIMIT, bundle
from arena_runtime import HERE, controller_id, dump, sha, snapshot, stage_author
from competition_results import ARENA_PROFILE, CHARACTER, NATIVE_COACH, verify_evidence
from instance_schema import TASK


COACHES = {1: "coach-1", 2: "coach-2", 3: NATIVE_COACH}


def stage_coaches(root):
    coaches = {}
    for level in (1, 2):
        name = COACHES[level]
        directory = root / name
        directory.mkdir()
        shutil.copyfile(HERE / "arena_coach.py", directory / "controller.py")
        (directory / "level.txt").write_text(str(level))
        coaches[name] = directory
    return coaches


def unpack(files, root):
    if not isinstance(files, dict) or "controller.py" not in files or len(files) > 1024:
        raise ValueError("expected up to 1,024 files including controller.py")
    root.mkdir()
    total = 0
    for name, content in files.items():
        if (len(name) > 512 or "\\" in name or "\0" in name
                or any(part in ("", ".", "..") for part in name.split("/"))
                or not isinstance(content, str)):
            raise ValueError("invalid bundle path or content")
        try:
            data = b64decode(content, validate=True)
        except ValueError as error:
            raise ValueError("invalid file encoding") from error
        total += len(data)
        if total > LIMIT:
            raise ValueError("controller bundle exceeds 64 MiB")
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


class Training:
    def __init__(self, root, seconds, play, coaches, image):
        self.root = root
        self.seconds = seconds
        self.play = play
        self.coaches = coaches
        self.image = image
        self.deadline = 0
        self.lock = Lock()
        self.attempts = 0
        self.passed = set()
        self.selected = None
        self.practice = root / "practice"
        self.practice.mkdir()

    async def start(self, _event):
        with self.lock:
            self.deadline = time.monotonic() + self.seconds

    async def stop(self, _event):
        with self.lock:
            self.deadline = 0

    def dispatch(self, request):
        if not isinstance(request, dict):
            raise ValueError("expected a command object")
        command = request.get("command")
        with self.lock:
            remaining = self.deadline - time.monotonic()
            if remaining <= 0:
                raise ValueError("training session is closed")
            if command == "time":
                return {"remaining_seconds": ceil(remaining), "accepted_practice_id": self.selected}
            if command == "submit":
                choice = request.get("practice_id")
                if type(choice) is not int or choice not in self.passed:
                    raise ValueError("select a completed practice_id")
                self.selected = choice
                dump(self.root / "selection.json", {"practice_id": choice})
                return {"accepted_practice_id": choice}
        if command == "spar":
            return self.spar(request, remaining)
        raise ValueError("unknown training command")

    def spar(self, request, remaining):
        level, side = request.get("level"), request.get("side")
        if type(level) is not int or level not in COACHES or side not in ("p1", "p2"):
            raise ValueError("use coach level 1, 2 or 3 and side p1 or p2")
        self.attempts += 1
        practice_id = self.attempts
        folder = self.practice / f"{practice_id:04d}"
        folder.mkdir()
        bundle = folder / "controller"
        unpack(request.get("files"), bundle)
        coach = COACHES[level]
        opponents = ("student", coach) if side == "p1" else (coach, "student")
        match = dict(track="rushdown", league="practice", character=CHARACTER,
                     p1=opponents[0], p2=opponents[1], game=practice_id)
        setups = {"student": bundle}
        if coach in self.coaches:
            setups[coach] = self.coaches[coach]
        match["image"] = self.image
        match["controllers"] = {k: controller_id(snapshot(v)) for k, v in setups.items()}
        dump(folder / "match.json", match)
        try:
            result = self.play(folder / "match", setups, match, timeout=min(120, remaining))
        except (ValueError, OSError, subprocess.SubprocessError) as error:
            log = folder / "match" / f"{side}-controller.log"
            detail = ""
            if log.is_file():
                with log.open("rb") as stream:
                    stream.seek(max(0, log.stat().st_size - 4096))
                    detail = stream.read(4096).decode(errors="replace")
            dump(folder / "failure.json", {"type": type(error).__name__, "error": str(error)})
            return {"error": "practice could not finish", "practice_id": practice_id, "controller_log": detail}
        _, hp1, hp2, frames = result["points"][0]
        hp, other = (hp1, hp2) if side == "p1" else (hp2, hp1)
        response = dict(practice_id=practice_id, level=level, side=side, hp=hp, coach_hp=other,
                        elapsed_frames=frames, outcome="win" if hp > other else "loss" if hp < other else "draw")
        dump(folder / "verified.json", result)
        dump(folder / "feedback.json", response)
        with self.lock:
            if time.monotonic() >= self.deadline:
                return {"error": "practice finished after deadline"}
            self.passed.add(practice_id)
        return response

    def entry(self, instance):
        entry = dict(instance=instance, practice_id=self.selected)
        if self.selected is not None:
            folder = self.practice / f"{self.selected:04d}"
            match = json.loads((folder / "match.json").read_text())
            verified = json.loads((folder / "verified.json").read_text())
            if verified != json.loads(json.dumps(verify_evidence(folder / "match", match))):
                raise ValueError("practice evidence changed")
            hashes = snapshot(folder / "controller")
            if controller_id(hashes) != match["controllers"]["student"]:
                raise ValueError("practiced controller changed")
            entry.update(files=bundle(folder / "controller"), sha256=hashes)
        return entry


async def serve(proc, training):
    while raw := await proc.stdout.readline():
        try:
            response = await asyncio.to_thread(training.dispatch, json.loads(raw))
        except (OSError, ValueError, RecursionError) as error:
            response = {"error": str(error)}
        if proc.returncode is not None:
            break
        proc.stdin.write(json.dumps(response).encode() + b"\n")
        await proc.stdin.drain()


async def harbor_session(root, task, profile, training):
    from harbor.job import Job
    from harbor.models.job.config import JobConfig
    from game_instructions import InstructionGuard
    from game_network import AgentNetwork, DOCKER_ENV, phase_records
    from game_offline import agent_flags, docker, verify_isolation

    config = dict(schema_version=2, **profile, jobs_dir=root / "harbor", job_name="training",
                  tasks=[{"path": str(task)}], n_samples=1, n_concurrent_trials=1,
                  retry={"max_retries": 0}, environment={"import_path": DOCKER_ENV}, quiet=True)
    flags = agent_flags(JobConfig.model_validate(config))
    if flags:
        profile["agents"][0].setdefault("kwargs", {})["skip_install"] = True
        if "--mounts" in flags:
            config["environment"]["mounts"] = json.loads(flags[flags.index("--mounts") + 1])
    job = await Job.create(JobConfig.model_validate(config))
    network = AgentNetwork()
    records = {}
    instance = json.loads((task / "tests/instance.json").read_text())
    sim = proc = handler = None

    async def start(event):
        nonlocal sim, proc, handler
        project = event.trial_name.lower() + "__env"
        sim, = docker("ps", "-q", "--no-trunc", "--filter", f"label=com.docker.compose.project={project}",
                      "--filter", "label=com.docker.compose.service=sim").split()
        proc = await asyncio.create_subprocess_exec(
            "docker", "exec", "-i", sim, "python", "/srv/arena_relay.py",
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, limit=REQUEST_LIMIT + 1)
        if await asyncio.wait_for(proc.stdout.readline(), 10) != b"ready\n":
            raise RuntimeError("Arena relay did not start")
        handler = asyncio.create_task(serve(proc, training))
        await training.start(event)

    async def stop(event):
        await training.stop(event)
        # Only this host hook writes the accepted snapshot, separately from
        # the mutable agent workspace and the relay's untrusted input stream.
        entry = training.entry(instance)
        subprocess.run(["docker", "exec", "-i", sim, "python", "-c",
                        "import sys;open('/data/entry.json','wb').write(sys.stdin.buffer.read())"],
                       input=json.dumps(entry).encode(), timeout=30, check=True)

    job.on_agent_started(start).on_agent_ended(stop)
    await InstructionGuard().on_job_start(job)
    token = phase_records.set((job.job_dir.resolve(), records))
    try:
        await network.on_job_start(job)
        await job.run()
    finally:
        if proc and proc.returncode is None:
            proc.terminate()
            await proc.wait()
        phase_records.reset(token)
        await network.on_job_end(None)
        dump(root / "isolation.json", records)
    if handler:
        await handler
    record, = records.values()
    if not verify_isolation(task, record.get("isolation"), record["agent"]):
        raise ValueError("incomplete Arena training isolation")


def train(root, resources, profile, seconds, play, image):
    from game_instructions import target
    from game_network import stage
    from game_preflight import validate_local_tasks
    if version("harbor") != "0.31.0":
        raise ValueError("install Harbor 0.31.0 in the active Python environment")
    agent = profile["agents"][0]
    codex_version = None
    if agent["name"] == "codex":
        kwargs = agent.setdefault("kwargs", {})
        codex_version = kwargs.setdefault("version", "0.167.1")
        kwargs["web_search"] = "disabled"
        config = kwargs.setdefault("config", {})
        config.setdefault("features", {}).update(apps=False, plugins=False, image_generation=False)
    elif agent["name"] == "claude-code":
        kwargs = agent.setdefault("kwargs", {})
        blocked = kwargs.get("disallowed_tools") or ""
        kwargs["disallowed_tools"] = ",".join(filter(None, (blocked, "WebSearch,WebFetch")))
    root.mkdir()
    source = root / "source" / TASK
    stage_author(source, resources, timeout=seconds, codex_version=codex_version)
    validate_local_tasks([source])
    task = stage(source, root / "prepared", mode="restricted",
                 instruction_target=target(agent["name"], "coding"))
    validate_local_tasks([task], prepared=True)
    training = Training(root, seconds, play, stage_coaches(root), image)
    asyncio.run(harbor_session(root, task, profile, training))
    trial, = (root / "harbor/training").glob("*/result.json")
    result = json.loads(trial.read_text())
    exception = (result.get("exception_info") or {}).get("exception_type")
    statuses = {None: "complete", "AgentTimeoutError": "deadline", "NonZeroAgentExitCodeError": "agent_error"}
    if exception not in statuses or not result.get("finished_at"):
        raise ValueError(f"Harbor training failed ({exception}); see {trial}")
    if training.selected is None:
        raise ValueError(f"no successful practice was submitted; see {trial}")
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    if (rewards.get("success") != 1 or rewards.get("submission_accepted") != 1 or rewards.get("infra_error")
            or rewards.get("resource_monitor_missing", 1) or rewards.get("resource_step_error")):
        raise ValueError(f"Harbor did not verify the submission and monitor; see {trial}")
    entry = json.loads((trial.parent / "artifacts/data/entry.json").read_bytes())
    if entry != training.entry(json.loads((task / "tests/instance.json").read_text())):
        raise ValueError("collected snapshot differs from the accepted submission")
    hashes = snapshot(training.practice / f"{training.selected:04d}" / "controller", root / "submission")
    if hashes != entry["sha256"]:
        raise ValueError("training source changed during sealing")
    dump(root / "submission.json", {
        "profile": ARENA_PROFILE,
        "practice_id": training.selected,
        "seconds": seconds,
        "image": image,
        "runtime_sha256": entry["instance"]["runtime_sha256"],
        "isolation_sha256": sha(root / "isolation.json"),
        "task_digest": (task / "DIGEST").read_text().strip(),
        "trial_sha256": sha(trial),
        "trial_id": result["id"],
        "resource_enforced": rewards["resource_enforced"],
        "status": statuses[exception],
        "sha256": hashes,
        "model": {"agent": agent["name"], "model_name": agent.get("model_name"),
                  "agent_version": result["agent_info"]["version"],
                  "reasoning_effort": agent.get("kwargs", {}).get("reasoning_effort")},
        "trial": str(trial.relative_to(root)),
    })
