"""Author blind controllers with Harbor, then run their verified bytes offline."""

import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
from efe import load_env
import files_image
import game_network
from game_conditions import report_record
from game_instructions import target
from game_preflight import validate_task
from game_reports import aggregate
from game_schemas import load_schema
from prepare_games import load_suite
import task_conventions as tc

sys.path.insert(0, str(Path(__file__).parent))
from submission import read_controller

RUNNER = """\
import hashlib
import os
from pathlib import Path

file = Path("/solution/controller.py")
digest = Path("/solution/controller.sha256").read_text().strip()
if hashlib.sha256(file.read_bytes()).hexdigest() != digest:
    raise RuntimeError("controller digest mismatch")
file.chmod(0o444)
file.parent.chmod(0o555)
os.setgroups([])
os.setgid(65534)
os.setuid(65534)
os.chdir("/tmp")
os.execve("/usr/local/bin/python", ["python", "-B", str(file)],
          {"PATH": "/usr/local/bin:/usr/bin:/bin", "PYTHONPATH": "/app",
           "HOME": "/tmp", "PYTHONUNBUFFERED": "1"})
"""


def write_executable(path, text):
    path.write_text(text)
    path.chmod(0o755)


def author_task(task, source, timeout, reference):
    for folder in ("environment", "tests", "solution"):
        (task / folder).mkdir(parents=True)
    dockerfile = source / "environment/Dockerfile"
    shutil.copyfile(dockerfile, task / "environment/Dockerfile")
    interface = (source / "instruction.md").read_text().split("## Client", 1)[1].split("## External material", 1)[0]
    interface = interface.replace("/app/output/board.png", "/tmp/board.png")
    (task / "instruction.md").write_text(f"""# Black Box controller

Find a placement of the hidden balls consistent with the native beam puzzle.
Write one self-contained Python file to `/app/output/controller.py`.
During this authoring session you have the public client and can test your code
with synthetic inputs. Your submitted program will see the actual puzzle for
the first time when it calls `GameClient.observe()` in a separate container.

Submit a nonempty regular file up to 1 MiB, not a link. Missing or invalid
Python scores zero. The file runs once after it is frozen. Use the Python standard
library and the public client. Once running, the program can observe and act
until the puzzle ends. It must run unattended. Use `/tmp` for temporary files.
Execution has its own {timeout:g} seconds, with the same CPU, memory, disk
and process caps as authoring, no external network and no model access.
Read the action budget via `GameClient.spec()["max_steps"]`. Each trial has
one episode, no reset. Native completion scores 100; otherwise you score 0.

Use the supplied materials and your own code. Do not look up or download
solutions, policies or demonstrations.

## Client{interface}""")
    (task / "task.toml").write_text(f"""schema_version = "1.3"
artifacts = ["/app/output/"]

[task]
name = "game-exam/{task.name}"

[metadata]
task_type = "policy"
simulator = "blackbox_author"
protocol = "game-submission/1.0"
robot = "game-agent"
family = "blind"
instance_seed = 0
dynamics = "static"

[metadata.agent_instructions.by_type]
coding = "instruction.md"

[agent]
timeout_sec = {timeout:g}
network_mode = "public"

[environment]
build_timeout_sec = 1200

[verifier]
timeout_sec = 120
environment_mode = "separate"
network_mode = "no-network"

[[verifier.collect]]
service = "main"
command = "kill -9 -1 2>/dev/null; exit 0"
timeout_sec = 30
""")
    instance = load_schema("blackbox_author").INSTANCE
    for folder in ("environment", "tests"):
        (task / folder / "instance.json").write_text(json.dumps(instance, indent=2) + "\n")
    lines = [dockerfile.read_text().splitlines()[0], "COPY test.sh instance.json /tests/"]
    for image, prefix, files in (
        ("game-files", "", ["config_schema", "reducers"]),
        ("game-submission-files", "", ["submission_config", "submission_grade", "sandbox"]),
        ("blackbox-files", "author/", ["instance_schema", "adapter"]),
    ):
        for name in files:
            lines.append(f"COPY --from={files_image.image(image)} /{prefix}{name}.py /tests/{name}.py")
    (task / "tests/Dockerfile").write_text("\n".join(lines) + "\n")
    write_executable(task / "tests/test.sh", "#!/bin/bash\nrm -rf /logs/verifier/*\npython3 /tests/submission_grade.py\n")
    if reference:
        actions = json.loads((source / "solution/actions.json").read_text())
        (task / "solution/controller.py").write_text(
            "import os\nfrom pathlib import Path\nfrom game_client import GameClient\n"
            "assert os.getuid() == 65534 and 'OPENAI_API_KEY' not in os.environ\n"
            "assert not os.access(Path(__file__), os.W_OK)\n"
            f"actions = {actions!r}\n"
            "game = GameClient()\nview = game.observe()\n"
            "for action in actions:\n    view = game.step(action, view['step'])\n"
            "assert view['done'] and view['observation']['native_status'] == 1\n")
        write_executable(task / "solution/solve.sh",
                         "#!/bin/sh\nset -eu\ncp /solution/controller.py /app/output/controller.py\n")
    tc.normalize(task)
    validate_task(None, task)


def freeze(trial, row):
    # GameRecords checks Harbor's exception policy, verifier and locked task.
    if not row["valid"]:
        return "infrastructure", None
    if row["success"] != 1:
        return "no_submission", None
    artifact = trial / "artifacts/app/output/controller.py"
    if any(parent.is_symlink() for parent in (artifact.parent, artifact.parent.parent, trial / "artifacts")):
        raise ValueError("unexpected symlink in collected controller path")
    code = read_controller(artifact)
    digest = hashlib.sha256(code).hexdigest()
    final = json.loads((trial / "verifier/final.json").read_text())
    if final["submission_sha256"] != {"controller.py": digest}:
        raise ValueError("submission digest differs from the isolated verifier")
    return "submitted", (code, digest)


def execution_task(destination, row, source, code, digest):
    # Staging itself normalizes text. Only install the exact verified bytes afterwards.
    destination = game_network.stage(source, destination.parent, "restricted", instruction_target=target("oracle"))
    solution = destination / "solution"
    (solution / "actions.json").unlink()
    (solution / "controller.py").write_bytes(code)
    (solution / "controller.sha256").write_text(digest + "\n")
    (solution / "run_controller.py").write_text(RUNNER)
    write_executable(solution / "solve.sh", "#!/bin/sh\nset -eu\nexec python /solution/run_controller.py\n")
    for path in (destination / "tests/instance.json", destination / "environment/sim/instance.json"):
        instance = json.loads(path.read_text())
        instance.update(interaction="frozen", controller_sha256=digest)
        path.write_text(json.dumps(instance, indent=2) + "\n")
    (destination / "DIGEST").write_text(tc.digest(destination) + "\n")
    validate_task(row, destination, prepared=True)
    return destination


def harbor_job(output, name, tasks, agent, parallel):
    config = output / f"{name}.json"
    config.write_text(json.dumps({
        "schema_version": 2, "environment": {"import_path": game_network.DOCKER_ENV},
        "tasks": [{"path": str(task), "source": tc.task_toml(task)["metadata"]["simulator"]}
                  for task in tasks], "agents": [agent],
        "n_samples": 1, "retry": {"max_retries": 0}, "n_concurrent_trials": parallel,
    }, indent=2) + "\n")
    with (output / f"{name}.log").open("w") as log:
        proc = subprocess.run([sys.executable, "scripts/efe.py", "run", "-c", str(config),
                               "--plugin", "game_instructions:InstructionGuard",
                               "--plugin", "game_harbor:GameRecords",
                               "--jobs-dir", str(output / "jobs"), "--job-name", name, "-y"],
                              cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    job = output / "jobs" / name
    path = job / "game-report/summary.json"
    if not path.is_file():
        raise RuntimeError(f"Harbor job {name} produced no report; see {log.name}")
    summary = json.loads(path.read_text())
    rows = {row["task"]: row for row in summary["trials"]}
    if len(rows) != len(summary["trials"]) or not rows.keys() <= {task.name for task in tasks}:
        raise ValueError("unexpected or duplicate Harbor trial")
    complete = proc.returncode == 0 and summary["report_status"] == "complete"
    return job, rows, complete


def frozen_summary(entries, plans):
    # Keep every planned attempt in the denominator, including invalid submissions.
    records, trials = {}, []
    for key, entry in entries.items():
        exam = plans[entry["task"]]
        record = report_record(exam.instance, "standard", entry["source_digest"])
        record["conditions"]["interaction"] = "frozen"
        records[key] = record
        if entry["status"] == "infrastructure":
            continue
        row = entry.get("execution")
        if row is None:
            if entry["status"] != "no_submission":
                raise ValueError("missing verified execution")
            row = dict(valid=True, success=0, steps=0, native_metrics={"normalized_score": 0})
        trials.append(dict(row, task=key))
    return aggregate(trials, records)


def run(output, agent, attempts, parallel, family=None):
    if version("harbor") != "0.31.0":
        raise ValueError("install Harbor 0.31.0")
    who = target(agent.get("import_path") or agent.get("name"), kwargs=agent.get("kwargs"))
    if who.agent_type != "coding" and who.agent_id not in ("oracle", "nop"):
        raise ValueError("Black Box authoring requires a coding agent")
    suite, plans = load_suite("blackbox")
    output.mkdir(mode=0o700, parents=True)
    for image in [*suite["files_images"], "game-submission-files"]:
        files_image.build(image)
    author_paths = []
    cases = {}
    for attempt in range(1, attempts + 1):
        for number, row in enumerate(suite["tasks"], 1):
            if family and row["family"] != family:
                continue
            source, config, _ = plans[row["name"]]
            author = output / "author-tasks" / f"bb-author-{attempt}-{number}-standard"
            timeout = config["agent"]["timeout_sec"]
            author_task(author, source, timeout, who.agent_id == "oracle")
            cases[author.name] = (attempt, row, source)
            author_paths.append(game_network.stage(author, output / "prepared", "restricted", instruction_target=who))
    authors, submissions, complete = harbor_job(output, "author", author_paths, agent, parallel)

    entries = {}
    for author_id, (attempt, row, source) in cases.items():
        result = entries[author_id] = {
            "task": row["name"], "attempt": attempt, "status": "infrastructure",
            "source_digest": (source / "DIGEST").read_text().strip(),
        }
        if author_id not in submissions:
            continue
        submission = submissions[author_id]
        trial = authors / submission["trial"]
        status, controller = freeze(trial, submission)
        result.update(status=status, author_result=str(trial / "result.json"), author=submission)
        if controller:
            code, digest = controller
            task = output / "execution-tasks" / author_id / row["name"]
            execution_task(task, row, source, code, digest)
            result.update(controller_sha256=digest, execution_task=str(task), status="infrastructure")

    report = output / "frozen-report.json"
    jobs = [str(authors)]

    def save():
        summary = frozen_summary(entries, plans)
        summary.update(suite=suite["name"], family_filter=family, attempts=attempts, jobs=jobs,
                       author_seconds=900, execution_seconds=900, entries=entries,
                       orchestrator_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                       evidence_complete=complete and summary["complete"])
        report.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
        return summary

    summary = save()
    for attempt in range(1, attempts + 1):
        pending = {entry["task"]: entry for entry in entries.values()
                   if entry["attempt"] == attempt and "execution_task" in entry}
        if not pending:
            continue
        tasks = [Path(entry["execution_task"]) for entry in pending.values()]
        job, executions, verified = harbor_job(output, f"execute-{attempt}", tasks, {"name": "oracle"}, parallel)
        complete = complete and verified
        jobs.append(str(job))
        for name, row in executions.items():
            entry = pending[name]
            if row["digest"] != (Path(entry["execution_task"]) / "DIGEST").read_text().strip():
                raise ValueError("execution differs from the sealed task")
            if not row["valid"]:
                status = "infrastructure"
            elif row["success"] == 1:
                status = "solved"
            elif row["exception"] == "AgentTimeoutError" or row["terminal_reason"] == "time_limit":
                status = "execution_timeout"
            else:
                status = "unsolved"
            entry.update(status=status, execution=row, execution_result=str(job / row["trial"] / "result.json"))
        summary = save()
    print(report)
    if not summary["evidence_complete"]:
        raise RuntimeError("incomplete frozen evaluation; inspect the linked Harbor jobs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--attempts", type=int, default=1)
    parser.add_argument("--parallel", type=int, default=1)
    parser.add_argument("--family", choices=("compact", "classic", "variable"))
    args = parser.parse_args()
    output = args.output.resolve()
    if output.is_relative_to(ROOT) or args.attempts < 1 or args.parallel < 1:
        parser.error("provide a new output directory outside the repository and positive counts")
    (agent,) = json.loads(args.profile.read_text())["agents"]
    load_env()
    run(output, agent, args.attempts, args.parallel, args.family)


if __name__ == "__main__":
    main()
