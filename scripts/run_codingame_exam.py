#!/usr/bin/env python3
"""CodinGame source, prompt and reference helpers for the registered task generator."""
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "game_first_exam/benchmarks/codingame"
EXAMS = json.loads((GAME / "exams.json").read_text())
BASE_SOURCE = "docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db"


def write(path, contents):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(contents)


def as_json(value):
    return json.dumps(value, ensure_ascii=False, indent=2) + "\n"


def copied(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)


def validate_native(native):
    digest_file = native / "sha256.json"
    expected = json.loads(digest_file.read_text())
    actual = {str(path.relative_to(native)) for path in native.rglob("*")
              if path.is_file() and not path.is_symlink() and path != digest_file}
    if actual != expected.keys():
        raise ValueError("Native package file list differs from its manifest")
    for name, digest in expected.items():
        with (native / name).open("rb") as file:
            if hashlib.file_digest(file, "sha256").hexdigest() != digest:
                raise ValueError(f"Native package hash mismatch: {name}")


def package_engine(native, env, exam, config, *, practice=False):
    shutil.copytree(native / "java", env / "engine/java", symlinks=True)
    for name in ("classes", "deps"):
        shutil.copytree(native / exam / name, env / "engine" / name)
    if "upstream_boss" in config["styles"]:
        shutil.copytree(native / exam / "boss", env / "engine/boss")
    if not practice:
        source_demo = env / "engine/classes/view/demo.js"
        if source_demo.exists():
            copied(source_demo, env / "engine/src/main/resources/view/demo.js")
        else:
            write(env / "engine/src/main/resources/view/demo.js", "export const demo = null;\n")
    if config.get("backend") == "meanmax-legacy":
        copied(GAME / "legacy_match.py", env / "engine/legacy_match.py")
    for name in ("baseline.py", "match.py", "seat.py"):
        copied(GAME / name, env / "engine" / name)
    config = config.copy()
    if practice:
        config.pop("formal_case", None)
        config.pop("formal_cases", None)
        config.pop("formal_seed", None)
    else:
        config.pop("practice_case", None)
        config.pop("practice_seed", None)
    if practice and config["seats"] == 1:
        copied(native / exam / "case/test1.json", env / "engine/case/test1.json")
    write(env / "engine/exam.json", as_json(config))


def manual_path(exam):
    return GAME / "manuals" / f"{exam}.md"


def render_instruction(exam, condition, *, fixed_opponents=False):
    if condition != "practice":
        raise ValueError("Only practice followed by submission is supported")
    directory = GAME / "instructions"
    instructions = (directory / f"{exam}.md").read_text()
    if exam == "ants":
        schedule = ("Play both seat orders against the fixed strong opponent on each scheduled seed. "
                    "The practice opponent may differ from the formal opponent."
                    if fixed_opponents else "Play both seat orders on each scheduled seed.")
        scoring = ("Average the seat-balanced credits across the scheduled seeds."
                   if fixed_opponents else "Average the credits over the scheduled matches.")
        instructions = instructions.replace("{{schedule}}", schedule).replace(
            "{{scoring}}", "A win, draw or loss earns 1, 0.5 or 0. " + scoring)
    condition_text = (directory / "practice.inc").read_text().strip()
    client = (directory / "client.inc").read_text().strip()
    points = {
        "selenia": "`points` gives the raw transport score.",
        "bender": "`points` gives the output length. Check the success flag in `scores` first.",
        "blockout": "`points` is 1 for success and 0 otherwise.",
        "minesweeper": "`points` is 1 for success and 0 otherwise.",
    }
    client = client.replace("{{points}}", points.get(exam, "`points` is null in multiplayer games."))
    manual = manual_path(exam)
    if manual.is_file():
        title = manual.read_text().splitlines()[0].removeprefix("# ")
        instructions = instructions.replace(
            "## Rules",
            f"Read the offline **{title}** with `cat /app/manual.md` during authoring. "
            "This starts no match.\n\n## Rules",
        )
    shared = (directory / "shared.inc").read_text().strip()
    return instructions.replace("{{condition}}", condition_text).replace("{{client}}", client) + "\n" + shared + "\n"


def oracle(exam):
    """Ship just this game's reference in the solution directory."""
    import ast

    style = {"ants": "crystals", "seabed": "center", "olymbits": "hurdles", "selenia": "closest", "bender":"path", "locm":"creatures", "snakebyte":"forage", "knights":"first", "poker":"call", "blockout":"pack", "minesweeper":"deduce",
             "kitchen":"helper", "potions":"greedy", "ocean":"navigate", "meanmax":"collect"}[exam]
    source = (GAME / "baseline.py").read_text()
    functions = [ast.get_source_segment(source, node) for node in ast.parse(source).body
                 if isinstance(node, ast.FunctionDef) and node.name in {"rows", "values", exam}]
    program = "import collections\nimport sys\n\n" + "\n\n".join(functions)
    program += f"\n\ntry:\n    {exam}({style!r})\nexcept EOFError:\n    pass\n"
    return ("#!/bin/bash\nset -euo pipefail\nmkdir -p /app/output\n"
            "cat > /app/output/bot.py <<'PYTHON'\n" + program + "PYTHON\n"
            "codingame-practice /app/output/bot.py | tee /app/output/practice.txt\n")
