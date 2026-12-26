"""Regenerate registered authoring tasks or build isolated practice and tournament engines."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import files_image
from set_agent_egress import HOSTS
from game_schemas import load_schema
import run_codingame_exam as cg
import task_conventions as tc

ROOT, GAME = cg.ROOT, cg.GAME
IMAGE = "codingame-files"
SCHEMA = load_schema("codingame")
TRACKS = json.loads((GAME / "tracks.json").read_text())
BASE = cg.BASE_SOURCE


def image_ref(exam):
    return f"local/codingame-{exam}:{cg.EXAMS[exam]['revision']}"


def pin_sources():
    directory = ROOT / "game_first_exam/images" / IMAGE
    directory.mkdir(exist_ok=True)
    sources = ["adapter.py", "instance_schema.py", "catalog.json", "practice_client.py",
               "practice.py", "match.py", "seat.py", "legacy_match.py", "baseline.py"]
    sources += sorted(str(p.relative_to(GAME)) for p in (GAME / "manuals").glob("*.md"))
    spec = dict(image=files_image.tag(IMAGE), source=str(GAME.relative_to(ROOT)),
                files={f: files_image.sha256(GAME / f) for f in sources})
    manifest = directory / "FILES.json"
    cg.write(manifest, cg.as_json(spec))
    spec["image"] += "@sha256:" + hashlib.sha256(files_image.oci(IMAGE)[0]).hexdigest()
    cg.write(manifest, cg.as_json(spec))


def copy(name, target, image=IMAGE):
    return f"COPY --from={files_image.image(image)} /{name} {target}\n"


def native(args, exam):
    """Prebuild the native-only layer once. No engine bytes enter the author image."""
    root = args.output / exam
    cfg = dict(cg.EXAMS[exam], id=exam)
    for role in ("practice", "judge"):
        folder = root / role
        cg.package_engine(args.native, folder, exam, cfg, practice=role == "practice")
        cg.write(folder / "Dockerfile", f"FROM {BASE}\nCOPY engine/ /opt/codingame/\n")
    cg.copied(GAME / "seat.py", root / "seat/seat.py")
    cg.write(root / "seat/Dockerfile", f"FROM {BASE}\nCOPY seat.py /opt/seat.py\n")
    subprocess.run(["docker", "build", "--network", "none", "-t", image_ref(exam), root / "practice"], check=True)


def render(track, exam):
    inst = SCHEMA.instance(track, exam)
    name = inst["env_id"]
    task = tc.task_dir(name)
    env = task / "environment"
    title = cg.EXAMS[exam]["title"]
    for directory in (env, task / "tests"):
        cg.write(directory / "instance.json", cg.as_json(inst))
    cg.write(task / "task.toml", f"""schema_version = "1.3"
artifacts = [{{ source = "/data/", service = "sim" }}, "/app/output/"]

[task]
name = "embodied-first-exam/{name}"
description = "Practise and submit a Python policy for {title}."
keywords = ["game", "codingame", "standard-mode"]

[metadata]
task_type = "trajectory"
simulator = "codingame"
robot = "game-agent"
family = "{exam}"
dynamics = "dynamic"
protocol = "game-submission/1.0"
oracle = "full"
instance_seed = {inst['seed']}
expert_time_estimate_hours = 1.0

[metadata.agent_instructions.by_type]
coding = "instruction.md"

[verifier]
timeout_sec = 120.0
environment_mode = "separate"
network_mode = "no-network"

[[verifier.collect]]
service = "main"
command = "kill -9 -1 2>/dev/null; exit 0"
timeout_sec = 30

[[verifier.collect]]
service = "sim"
command = "python3 /opt/codingame/practice.py seal"
timeout_sec = 60

[agent]
timeout_sec = 600.0
network_mode = "allowlist"
allowed_hosts = {json.dumps(HOSTS)}

[environment]
network_mode = "no-network"
build_timeout_sec = 1200.0
cpus = 2
memory_mb = 1536
storage_mb = 2048
""")
    cg.write(task / "README.md", f"""# {name}

| | |
|---|---|
| Twin | None. Native player input is confined to the submitted program. |

## Task
Practise and submit a policy for {title} in the {track}-agent suite.

## Difficulty
Implement a persistent decision loop within native reply deadlines.

## Reference solution
The reference completes public practice and saves a standalone program.

## Verification
The offline verifier checks the frozen submission against practice evidence and the author snapshot.
The arena scores the scheduled games separately.
""")
    cg.write(task / "instruction.md", cg.render_instruction(exam, "practice", fixed_opponents=track == "one"))
    cg.write(env / "docker-compose.yaml", """services:
  main:
    cap_drop: [NET_RAW]
    depends_on:
      sim:
        condition: service_healthy
  sim:
    build:
      context: sim
    working_dir: /opt/codingame
    command: python3 /opt/codingame/practice.py
    healthcheck:
      test: ["CMD-SHELL", "test -f /tmp/practice-ready"]
      interval: 1s
      timeout: 2s
      retries: 30
    environment:
      RCB_WALL_CLOCK_S: "600"
""")
    client = copy("practice_client.py", "/opt/practice-client.py")
    if cg.manual_path(exam).exists():
        client += copy(f"manuals/{exam}.md", "/app/manual.md") + "RUN chmod 444 /app/manual.md\n"
    cg.write(env / "Dockerfile", f"FROM {BASE}\nWORKDIR /app\n" + client +
             "COPY practice-launcher /usr/local/bin/codingame-practice\n"
             "RUN chmod 755 /usr/local/bin/codingame-practice && mkdir -p /app/output\n")
    cg.write(env / "practice-launcher", '#!/bin/sh\nexec /usr/local/bin/python3 -I -u /opt/practice-client.py "$@"\n')
    cg.write(env / ".dockerignore", "*\n!practice-launcher\n")
    sim = f"FROM {image_ref(exam)}\n"
    for f in ("practice.py", "match.py", "seat.py", "baseline.py", "legacy_match.py"):
        sim += copy(f, "/opt/codingame/" + f)
    cg.write(env / "sim/Dockerfile", sim)
    verifier = f"FROM {BASE}\nCOPY test.sh instance.json /tests/\n"
    for image, sources in (("game-files", ["config_schema.py", "reducers.py"]),
                           ("game-submission-files", ["sandbox.py", "submission_config.py", "submission_grade.py"]),
                           (IMAGE, ["instance_schema.py", "adapter.py", "catalog.json"])):
        for f in sources:
            verifier += copy(f, "/tests/" + f, image)
    cg.write(task / "tests/Dockerfile", verifier + "RUN chmod +x /tests/test.sh\n")
    cg.write(task / "tests/test.sh", "#!/bin/bash\nset -eu\nmkdir -p /logs/verifier\npython3 /tests/submission_grade.py\n")
    cg.write(task / "solution/solve.sh", cg.oracle(exam))
    for script in ("solution/solve.sh", "tests/test.sh"):
        (task / script).chmod(0o755)
    tc.normalize(task)
    return f'\n[[tasks]]\nname = "{name}"\nbenchmark = "codingame"\nfamily = "{exam}"\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--native", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--exam", choices=cg.EXAMS, action="append")
    args = parser.parse_args()
    if args.render:
        catalog = {name: dict(revision=cfg["revision"], seed=cfg.get("practice_seed", 0),
                              tracks=[t for t, spec in TRACKS.items() if name in spec["games"]])
                   for name, cfg in cg.EXAMS.items()}
        cg.write(GAME / "catalog.json", cg.as_json(catalog))
        pin_sources()
        manifest = '[protocols]\nstandard = ["game-submission/1.0"]\n'
        for track, spec in TRACKS.items():
            for exam in spec["games"]:
                manifest += (f'\n[[tasks]]\nname = "codingame-{track}-{exam}-standard"\n'
                             f'source_task = "{exam}"\nprotocol = "game-submission/1.0"\n')
        cg.write(ROOT / "game_first_exam/tests/benchmarks/codingame/exported.toml", manifest)
        for track, spec in TRACKS.items():
            suite = f"""schema_version = "game-suite/2.1"
version = "2.0.0"
tier = "development"
name = "codingame-{track}"
files_images = ["codingame-files", "game-files", "game-submission-files"]
"""
            suite += "".join(render(track, exam) for exam in spec["games"])
            cg.write(ROOT / f"configs/game_suites/codingame-{track}.toml", suite)
    else:
        if not args.native or not args.output or args.output.resolve().is_relative_to(ROOT):
            parser.error("Supply --native and a fresh --output outside the checkout")
        if args.output.exists() and any((args.output / exam).exists() for exam in args.exam or cg.EXAMS):
            parser.error("Choose an unused output directory for each selected engine")
        cg.validate_native(args.native)
        for exam in args.exam or cg.EXAMS:
            native(args, exam)


if __name__ == "__main__":
    main()
