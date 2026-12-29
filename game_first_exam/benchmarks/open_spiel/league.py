"""Author and play a side-swapped round robin for one native OpenSpiel game."""
import argparse
from contextlib import ExitStack
import csv
from hashlib import sha256
from importlib.metadata import version
from io import StringIO
import json
import os
from pathlib import Path
from random import Random
import re
from secrets import randbits, token_hex
import select
import shutil
import subprocess
import sys
from time import monotonic

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from league_game import ControllerFailure, play, start
from league_practice import EXAMPLES, examples
from league_results import verify, schedule_for

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from game_first_exam.runtime import controller_submission as submission
from game_first_exam.runtime.recording import Recorder

BASE = "docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db"
DEPENDENCIES_IMAGE = "game-exam-open-spiel-deps"
INSTALL = ("COPY requirements.txt /tmp/requirements.txt\n"
           "RUN pip install --timeout 120 --no-cache-dir --only-binary=:all: --no-deps -r /tmp/requirements.txt && pip check\n")
AUTHOR_DEFAULTS = {"schema_version": 2, "n_samples": 1, "n_concurrent_trials": 1, "retry": {"max_retries": 0}}
MOVE_SECONDS = 10


def write_json(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")


def official_cases(track, seed):
    rng = Random(seed)
    cases = []
    for example in examples(track):
        case = {**example, "opening": [], "seed": rng.randrange(2**32, 2**63)}
        if track != "backgammon":
            while True:
                _, state, _ = start(case)
                opening = []
                for _ in range(4):
                    action = rng.choice(state.legal_actions())
                    opening.append(action)
                    state.apply_action(action)
                if all(other["parameters"] != case["parameters"] or other["opening"] != opening
                       for other in cases):
                    case["opening"] = opening
                    break
        cases.append(case)
    return cases


def stage_author(task, track, seconds, move_seconds, dependencies_image):
    import task_conventions as tc

    env, tests, solution = (task / name for name in ("environment", "tests", "solution"))
    for directory in (env, tests, solution):
        directory.mkdir(parents=True)
    for name in ("league_game.py", "league_practice.py"):
        shutil.copyfile(HERE / name, env / name)
    shutil.copyfile(submission.__file__, tests / "submission.py")
    (task / "instruction.md").write_text((HERE / "league_author.md").read_text().format(
        track=track, move_seconds=move_seconds))
    (task / "README.md").write_text(
        f"## Task\nWrite a Python controller for {track}.\n\n"
        "## Difficulty\nPractice on three public examples. Official matches swap seats.\n\n"
        "## Reference solution\nOracle submits the first legal action policy.\n\n"
        "## Verification\n`tests/submission.py` validates the frozen source. The league referee scores matches.\n")
    task_id = f"embodied-first-exam/{task.name}"
    (task / "task.toml").write_text(
        'schema_version = "1.3"\nartifacts = ["/app/output/"]\n'
        f'[task]\nname = "{task_id}"\n[metadata]\ntask_type = "policy"\nsimulator = "{track}"\n'
        'family = "controller"\nrobot = "game-agent"\ndynamics = "static"\noracle = "full"\n'
        '[metadata.agent_instructions.by_type]\ncoding = "instruction.md"\n'
        f'[agent]\ntimeout_sec = {seconds}\nnetwork_mode = "public"\n'
        '[environment]\nbuild_timeout_sec = 1200\ncpus = 1\nmemory_mb = 1024\nstorage_mb = 2048\n'
        '[verifier]\ntimeout_sec = 120\nenvironment_mode = "separate"\nnetwork_mode = "no-network"\n'
        '[[verifier.collect]]\nservice = "main"\ncommand = "kill -9 -1 2>/dev/null; exit 0"\ntimeout_sec = 30\n')
    # Keep tool installation independent of the per-tournament dependency tag.
    # These first layers match the standard coding environment's build cache.
    packages = "/usr/local/lib/python3.12/site-packages/"
    (env / "Dockerfile").write_text(
        f"FROM {BASE}\n"
        "RUN apt-get update && apt-get install -y --no-install-recommends bash curl git nodejs npm ca-certificates "
        "&& rm -rf /var/lib/apt/lists/*\n"
        "RUN npm install -g @openai/codex@0.167.1 && npm cache clean --force\n"
        f"COPY --from={dependencies_image} {packages} {packages}\n"
        "COPY league_game.py league_practice.py /app/\nRUN mkdir -p /app/output\nWORKDIR /app\n")
    (tests / "Dockerfile").write_text(f"FROM {BASE}\nCOPY test.sh submission.py /tests/\n")
    # The verifier reads the collected artifact. It compiles and hashes it without importing it.
    (tests / "test.sh").write_text(
        "#!/bin/sh\nrm -rf /logs/verifier/*\nset -eu\npython /tests/submission.py\n")
    (tests / "test.sh").chmod(0o755)
    (solution / "controller.py").write_text('def act(view):\n    return view["legal_actions"][0]["id"]\n')
    (solution / "solve.sh").write_text("#!/bin/sh\nset -eu\ncp /solution/controller.py /app/output/controller.py\n")
    (solution / "solve.sh").chmod(0o755)
    tc.normalize(task)


def load_profile(path):
    from game_instructions import target
    from game_network import check_agent_hosts
    from harbor.models.trial.config import AgentConfig

    raw = json.loads(path.read_text())
    if (not isinstance(raw, dict) or set(raw) - {"agents", *AUTHOR_DEFAULTS}
            or any(raw.get(key, value) != value for key, value in AUTHOR_DEFAULTS.items())
            or not isinstance(raw.get("agents"), list)
            or len(raw.get("agents", [])) != 1):
        raise ValueError(f"{path}: expected one native Harbor agent and no job overrides")
    agent, = raw["agents"]
    if (not isinstance(agent, dict) or set(agent) - {"name", "model_name", "kwargs", "extra_allowed_hosts",
                                                    "override_setup_timeout_sec"}
            or not agent.get("name") or (agent["name"] != "oracle" and target(agent["name"]).agent_type != "coding")):
        raise ValueError(f"{path}: expected Oracle or a registered coding agent")
    AgentConfig.model_validate(agent)
    check_agent_hosts(agent.get("extra_allowed_hosts", []))
    if agent["name"] in {"codex", "claude-code"}:
        kwargs = agent.setdefault("kwargs", {})
        if agent["name"] == "codex":
            kwargs["web_search"] = "disabled"
            kwargs.setdefault("config", {}).setdefault("features", {}).update(
                apps=False, plugins=False, image_generation=False)
        else:
            blocked = kwargs.get("disallowed_tools") or ""
            kwargs["disallowed_tools"] = ",".join(filter(None, (blocked, "WebSearch,WebFetch")))
    return agent


def author(output, source, label, agent):
    import game_network
    from game_instructions import target
    from league_author import verified_controller

    jobs = output / "author-jobs"
    prepared = output / "prepared" / label
    prepared.mkdir(parents=True)
    task = game_network.stage(source, prepared, "restricted",
                              instruction_target=target(agent["name"], "coding"))
    config = output / f"author-{label}.json"
    write_json(config, {"tasks": [{"path": str(task)}], "agents": [agent], **AUTHOR_DEFAULTS,
                        "environment": {"import_path": game_network.DOCKER_ENV}})
    paths = os.pathsep.join([str(ROOT / "scripts"), str(HERE), str(ROOT), os.environ.get("PYTHONPATH", "")])
    subprocess.run([sys.executable, str(ROOT / "scripts/efe.py"), "run", "-c", str(config),
                    "--plugin", "game_instructions:InstructionGuard", "--plugin", "league_author:AuthorEvidence",
                    "--jobs-dir", str(jobs), "--job-name", label, "-y", "--quiet"],
                   env={**os.environ, "PYTHONPATH": paths}, check=True)
    return verified_controller(jobs / label, task, agent)


def build_worker(output):
    context = output / "worker-image"
    context.mkdir()
    for name in ("requirements.txt", "league_worker.py"):
        shutil.copyfile(HERE / name, context / name)
    (context / "Dockerfile").write_text(
        f"FROM {BASE} AS dependencies\n" + INSTALL + "FROM dependencies\nCOPY league_worker.py /league_worker.py\n"
        'ENTRYPOINT ["python", "-I", "-B", "-u", "/league_worker.py"]\n')
    suffix = token_hex(8)
    dependencies_tag = f"{DEPENDENCIES_IMAGE}:{suffix}"
    subprocess.run(["docker", "build", "--target", "dependencies", "-t", dependencies_tag, str(context)],
                   check=True, timeout=1200)
    image = subprocess.check_output(["docker", "build", "--quiet", str(context)],
                                    text=True, timeout=1200).strip()
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        raise RuntimeError("Docker did not return the immutable worker image ID")
    return image, dependencies_tag


class Worker:
    def __init__(self, image, source, stack):
        name = "open-spiel-" + token_hex(8)
        mount = StringIO()
        csv.writer(mount, lineterminator="\n").writerow(
            ["type=bind", f"source={source}", "target=/submission/controller.py", "readonly"])
        self.process = subprocess.Popen(
            ["docker", "run", "--rm", "-i", "--name", name, "--network", "none",
             "--read-only", "--tmpfs", "/tmp:rw,noexec,nosuid,size=32m", "--user", "65534:65534",
             "--cpus", "1", "--memory", "1g", "--pids-limit", "64", "--cap-drop", "ALL",
             "--security-opt", "no-new-privileges", "--log-driver", "none",
             "--mount", mount.getvalue().removesuffix("\n"), image],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)
        stack.callback(self.close, name)
        self.received = b""
        try:
            if self.read_line(monotonic() + 60) != b'{"ready": true}':
                raise ValueError("wrong worker greeting")
        except (ControllerFailure, ValueError) as exc:
            raise RuntimeError(f"Docker could not start the controller worker for {source.name}") from exc
        os.set_blocking(self.process.stdin.fileno(), False)

    def close(self, name):
        # The Docker client and its container have separate lifetimes.
        if self.process.poll() is None:
            self.process.kill()
        self.process.communicate(timeout=10)
        subprocess.run(["docker", "rm", "-f", name], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=20)

    @staticmethod
    def remaining(deadline):
        left = deadline - monotonic()
        if left <= 0:
            raise ControllerFailure("decision_timeout")
        return left

    def read_line(self, deadline):
        while b"\n" not in self.received:
            if len(self.received) > 256:
                raise ControllerFailure("malformed_reply")
            ready, _, _ = select.select([self.process.stdout], [], [], self.remaining(deadline))
            if not ready:
                raise ControllerFailure("decision_timeout")
            part = os.read(self.process.stdout.fileno(), 257)
            if not part:
                raise ControllerFailure("controller_exited")
            self.received += part
        self.remaining(deadline)
        line, self.received = self.received.split(b"\n", 1)
        if len(line) > 256:
            raise ControllerFailure("malformed_reply")
        return line

    def move(self, observation, deadline):
        data = memoryview((json.dumps(observation) + "\n").encode())
        while data:
            _, ready, _ = select.select([], [self.process.stdin], [], self.remaining(deadline))
            if not ready:
                raise ControllerFailure("decision_timeout")
            try:
                data = data[os.write(self.process.stdin.fileno(), data):]
            except BlockingIOError:
                continue
            except BrokenPipeError as exc:
                raise ControllerFailure("controller_exited") from exc
        try:
            return json.loads(self.read_line(deadline))
        except (ValueError, RecursionError) as exc:
            raise ControllerFailure("malformed_reply") from exc


def match(directory, image, entries, case, move_seconds, controllers):
    recorder = Recorder(directory)
    font = ImageFont.truetype("DejaVuSansMono.ttf", 16)

    def record(state, event):
        recorder.event({**event, "state_sha256": sha256(state.serialize().encode()).hexdigest()})
        frame = Image.new("RGB", (640, 448), "#192229")
        draw = ImageDraw.Draw(frame)
        draw.text((20, 16), f"{entries[0]}  vs  {entries[1]}  |  Ply {state.move_number()}",
                  font=font, fill="#a3d5f2")
        draw.multiline_text((20, 53), str(state), font=font, fill="white", spacing=2)
        recorder.frame(np.asarray(frame))

    try:
        digests = [controllers[entry]["sha256"] for entry in entries]
        recorder.event({"event": "match", "entries": list(entries), "controllers": digests, "case": case})
        if None in digests:
            result = {"outcome": "forfeit", "seat": None if digests == [None, None] else digests.index(None),
                      "reason": "invalid_submission"}
        else:
            with ExitStack() as stack:
                sources = [directory.parent.parent / "controllers" / f"{entry}.py" for entry in entries]
                workers = [Worker(image, source, stack) for source in sources]

                def choose(seat, observation):
                    begin = monotonic()
                    choice = error = None
                    try:
                        choice = workers[seat].move(observation, begin + move_seconds)
                    except ControllerFailure as exc:
                        error = str(exc)
                    elapsed = monotonic() - begin
                    if elapsed >= move_seconds:
                        error = "decision_timeout"
                    if not isinstance(choice, str):
                        choice = None
                    recorder.event({"event": "decision", "seat": seat, "elapsed_s": elapsed,
                                    "choice": choice, "error": error})
                    if error:
                        raise ControllerFailure(error)
                    return choice

                result = play(case, choose, record)
        recorder.event({"event": "result", **result})
    finally:
        recorder.close()


def labeled(values):
    pairs = {}
    for value in values:
        label, sep, path = value.partition("=")
        if not sep or not path or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", label) or label in pairs:
            raise ValueError("use unique NAME=PATH entries with short ASCII names")
        pairs[label] = Path(path).resolve()
    return pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("track", choices=EXAMPLES)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--model", action="append", default=[], metavar="NAME=PROFILE.json")
    parser.add_argument("--entry", action="append", default=[], metavar="NAME=CONTROLLER.py")
    parser.add_argument("--author-seconds", type=int, default=1800)
    parser.add_argument("--move-seconds", type=int, default=MOVE_SECONDS)
    parser.add_argument("--verify", action="store_true", help="replay and check an existing report without Docker")
    args = parser.parse_args()
    output = args.output.resolve()
    if args.verify:
        checked = verify(output, official_cases, check_matches=True)
        if checked["track"] != args.track or checked != json.loads((output / "league-report.json").read_bytes()):
            raise ValueError("league report differs from the verified results")
        print("Verified", len(checked["matches"]), "matches")
        return
    profiles, sources = labeled(args.model), labeled(args.entry)
    entries = sorted(profiles.keys() | sources.keys())
    if profiles.keys() & sources.keys() or len(entries) < 2 or min(args.author_seconds, args.move_seconds) < 1:
        parser.error("supply at least two distinct entries and positive time budgets")
    if profiles:
        if version("harbor") != "0.31.0":
            raise ValueError("install Harbor 0.31.0")
        profiles = {name: load_profile(path) for name, path in profiles.items()}
    if output.is_relative_to(ROOT):
        parser.error("choose an output directory outside the repository")
    output.mkdir(mode=0o700, parents=True)
    draw = randbits(64)
    cases = official_cases(args.track, draw)
    schedule = schedule_for(entries, cases)
    write_json(output / "schedule.json", {
        "track": args.track, "draw": draw, "cases": cases, "move_seconds": args.move_seconds,
        "matches": schedule,
    })
    image, dependencies_image = build_worker(output)
    provenance = {
        "open_spiel": version("open-spiel"), "worker_image": image,
        "schedule_sha256": sha256((output / "schedule.json").read_bytes()).hexdigest(),
        "controllers": {},
    }
    if profiles:
        task = output / "author-tasks" / f"{args.track}-controller-standard"
        stage_author(task, args.track, args.author_seconds, args.move_seconds, dependencies_image)
        provenance["harbor"] = version("harbor")
        provenance["author_instruction_sha256"] = sha256((task / "instruction.md").read_bytes()).hexdigest()
        provenance["author_seconds"] = args.author_seconds
    controllers = output / "controllers"
    controllers.mkdir()
    for label in entries:
        if label in profiles:
            data, trial = author(output, task, label, profiles[label])
        else:
            data, trial = submission.read_controller(sources[label]), None
        digest = None
        if data is not None:
            destination = controllers / f"{label}.py"
            destination.write_bytes(data)
            destination.chmod(0o444)
            digest = sha256(data).hexdigest()
        provenance["controllers"][label] = {"sha256": digest, "author_trial": trial}
        write_json(output / "provenance.json", provenance)
    for number, row in enumerate(schedule, 1):
        directory = output / "matches" / f"{number:03d}"
        match(directory, image, row["entries"], cases[row["case_index"]], args.move_seconds, provenance["controllers"])
    checked = verify(output, official_cases)
    for row in checked["matches"]:
        write_json(output / row["artifacts"] / "match.json", row)
    report = output / "league-report.json"
    write_json(report, checked)
    print(report, flush=True)


if __name__ == "__main__":
    main()
