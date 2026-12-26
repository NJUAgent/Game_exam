"""Build private Harbor qualifying tasks using the pinned single-player dependency layers."""

import argparse
import copy
import json
from pathlib import Path
import shutil
import sys

from arena_core import HERE, config, MAPS, MODES

ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import game_network
from game_instructions import target
from task_conventions import digest, normalize, task_toml

EFFORTS = ("none", "low", "high", "max")


def instruction(text, profile):
    seat = "ABCD"[profile["slot"]]
    game = profile["mode"]
    title, body = text.split("## Client", 1)
    heading, _ = title.split("\n", 1)
    track = heading.split("·", 1)[1].strip()
    text = (
        f"""{heading}

You drive in a four-agent {game} series on {track}. In practice you control car {seat} (slot {profile["slot"]}, zero-based).

**Task.** Use the Python client to test and submit a key sequence or JavaScript driver for four two-lap races.

## Rules
- You get one development session. You can restart practice without limit during this session. Three native AI cars stand in for the other agents. You see your own HUD and a course outline.
- Only the last accepted upload races. Four independent races use this same frozen submission, including parameters and any action sequence. Each driver starts once from each of the four grid positions. Each race starts with fresh driver state at tick 0. No updates, retries or practice between races.
- All four drivers choose inputs before the shared world advances. Waiting for an image or decision does not advance race time.
- Your race ends at two laps, 10 seconds after the first finisher, or 300 race seconds, whichever comes first. Finishing on the last input counts.

## Scoring
- More finishes rank higher. Break ties by the sum of the four race scores. Equal totals with the same finish count share a rank.
- A finish scores 10 × (11 − place − finish_time_s / 300). Places 1–4 are determined by finish time, with equal times tied.
- Otherwise earn 40 × progress. Progress is the final net fraction of both laps rounded down to six decimal places and clamped to [0, 0.999999].
- No submission, a failed driver or an execution timeout scores zero for that race.

## Client"""
        + body
    )
    text = text.replace("place` (1–6)", "place` (1–4)").replace(
        "the official race pad", "the official races pad"
    )
    text = text.replace(
        "45 CPU seconds per driver and 900 wall seconds per run including image requests.",
        "45 CPU seconds per driver per race and 900 wall seconds per race shared by all four drivers, including image requests.",
    )
    text = text.replace("The official run checks wall time", "Each official race checks shared wall time")
    if game == "item":
        text = text.replace("0 to 255", "0 to 511").replace(
            "Nitro | Recover (R)", "Use first item | Recover (R)"
        )
        text = text.replace("‘Nitro’", "‘Use’").replace(
            "### Driving mechanics",
            """Add 256 to swap the two held items. Use (64), swap (256) and recover (128) require fresh presses. If both item buttons are newly pressed together, use precedes swap.

### Driving mechanics""",
        )
        lines = text.splitlines()
        for i, line in enumerate(lines):
            if line.startswith("- **Charge."):
                lines[i] = (
                    "- **Item boxes.** Collect a visible question-mark box to draw an item based on your current rank. A box takes time to respawn. Your HUD shows up to two items. In this mode drifting does not fill a nitro gauge."
                )
            if line.startswith("- **Nitro."):
                lines[i] = (
                    "- **Items.** Nitro accelerates. A shield absorbs a hit. A magnet accelerates your car. A banana drops a hazard behind you. A missile targets the car immediately ahead when one exists. A hit can slow or spin you."
                )
        text = "\n".join(lines) + "\n"
    return text


def validate_plan(plan):
    grid = json.loads((plan / "grid.json").read_text())
    if not isinstance(grid, list) or len(grid) != 4:
        raise ValueError("expected four entrants")
    family, mode = (grid[0]["profile"][k] for k in ("family", "mode"))
    for i, row in enumerate(grid):
        label = row["label"]
        if (
            label not in EFFORTS
            or row["task"] != f"qqspeed-{family}-arena-{label}-standard"
            or row["profile"] != config(family, mode, i)
        ):
            raise ValueError("unexpected grid")
        agent_config = json.loads((plan / (label + ".json")).read_text())
        (agent,) = agent_config["agents"]
        task = plan / row["task"]
        game_network.validate(task, task_toml(task))
        if (agent_config.get("schema_version") != 2
                or agent_config.get("environment") != {"import_path": game_network.DOCKER_ENV}
                or agent.get("kwargs", {}).get("skip_install") is not True
                or agent.get("name") != "codex"
                or digest(task) != row["digest"]):
            raise ValueError("expected the frozen restricted coding task")
        if (
            agent_config.get("timeout_multiplier", 1) != 1
            or agent_config.get("agent_timeout_multiplier") not in (None, 1)
            or agent_config.get("n_samples") != 1
            or agent_config["retry"]["max_retries"] != 0
            or agent.get("resume_trajectory")
            or any(
                agent.get(k) is not None
                for k in ("override_timeout_sec", "max_timeout_sec", "load_trajectory")
            )
        ):
            raise ValueError("a single fresh development window is required")
    if len({row["label"] for row in grid}) != 4:
        raise ValueError("duplicate entrant")
    return grid


def prepare(base, out, family, mode, offset=0):
    if offset not in range(4):
        raise ValueError("rotation")
    name = f"qqspeed-{family}-i01-standard"
    src = base / name
    out.mkdir(parents=True, exist_ok=False, mode=0o700)
    agents = json.loads((ROOT / "configs/harbor/codex-deepseek.json").read_text())
    grid = []
    for slot in range(4):
        level = EFFORTS[(slot + offset) % 4]
        profile = config(family, mode, slot)
        dst = out / "sources" / f"qqspeed-{family}-arena-{level}-standard"
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("solution", "README.md"))
        job = copy.deepcopy(agents)
        agent = job["agents"][0]
        agent["kwargs"]["reasoning_effort"] = level
        agent["kwargs"]["skip_install"] = True
        job["environment"] = {"import_path": game_network.DOCKER_ENV}
        task = dst / "task.toml"
        task.write_text(
            task.read_text()
            .replace(name, dst.name)
            .replace("five native rivals", "three practice rivals")
            .replace('oracle = "full"', 'oracle = "none"')
        )
        p = dst / "instruction.md"
        p.write_text(instruction(p.read_text(), profile))
        p = dst / "environment/docker-compose.yaml"
        p.write_text(p.read_text().replace("python3 /srv/practice.py", "python3 /srv/qualify.py"))
        for sub in ("environment/sim", "tests"):
            (dst / sub / "arena.json").write_text(json.dumps(profile))
        sim = dst / "environment/sim"
        files = ["qualify.py", "arena_core.py", "grid.js"]
        for f in files:
            shutil.copyfile(HERE / f, sim / f)
        with (sim / "Dockerfile").open("a") as f:
            f.write("\nCOPY arena.json " + " ".join(files) + " /srv/\n")
        tests = dst / "tests"
        shutil.copyfile(HERE / "check_seal.py", tests / "check_seal.py")
        with (tests / "Dockerfile").open("a") as f:
            f.write("\nCOPY arena.json check_seal.py /tests/\n")
        test = tests / "test.sh"
        test.write_text(
            test.read_text().split("python3 /tests/metric_rules.py")[0]
            + "python3 /tests/check_seal.py\n"
        )
        normalize(dst)
        dst = game_network.stage(dst, out, "restricted", instruction_target=target("codex"))
        job["tasks"] = [dict(path=str(dst.resolve()), source="qqspeed-arena")]
        (out / (level + ".json")).write_text(json.dumps(job, indent=2))
        freeze = digest(dst)
        grid.append(dict(label=level, profile=profile, task=dst.name, digest=freeze))
    (out / "grid.json").write_text(json.dumps(grid, indent=2) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--base", type=Path, default=ROOT / "game_first_exam/tasks/qqspeed")
    ap.add_argument("--map", choices=MAPS, default="city")
    ap.add_argument("--mode", choices=MODES, default="item")
    ap.add_argument("--offset", type=int, default=0, choices=range(4))
    args = ap.parse_args()
    prepare(args.base, args.out, args.map, args.mode, args.offset)
