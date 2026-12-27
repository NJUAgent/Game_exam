"""Execute the native referee and export only trusted result metadata."""
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path("/opt/codingame")


def load(path):
    return json.loads(path.read_text())


def save(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    tmp.replace(path)


def score(scores, seat):
    mine = scores[seat]
    opponents = [value for index, value in enumerate(scores) if index != seat]
    return sum((mine > opponent) + 0.5 * (mine == opponent) for opponent in opponents) / len(opponents)


def statement(exam, style):
    if style == "upstream_boss":
        if exam == "locm":
            return f"{ROOT}/java/bin/java -Xmx32m -cp {ROOT}/boss Player"
        return f"python3 -I -u {ROOT}/boss/Boss.py"
    return f"python3 -I -u {ROOT}/baseline.py {exam} {style}"


def cpu_counters():
    path = Path("/sys/fs/cgroup/cpu.stat")
    if not path.is_file():
        return {}
    return {key: int(value) for key, value in (row.split() for row in path.read_text().splitlines())}


def native(config, exam, phase, number, order, directory, bot):
    if phase != "practice":
        raise ValueError("Use the isolated arena for formal matches")
    placement = order.index("submission")
    seed = config.get(f"{phase}_seed", 0)
    case = config.get(f"{phase}_case", "-")
    if case != "-":
        case = str(ROOT / "case" / case)
        if exam == "minesweeper":
            data = load(Path(case))["testIn"]
            seed = int(data) if data != "testIn" else 0
    game = directory / "game.json"
    command = [
        str(ROOT / "java/bin/java"), "-XX:+UseSerialGC", "-Xmx384m",
        "--add-opens=java.base/java.lang=ALL-UNNAMED",
        f"-Dgameexam.minesweeper.seed={seed}", f"-Djava.io.tmpdir={directory}", f"-Dgameexam.exam={exam}", "-Dgameexam.viewer=false",
        "-cp", f"{ROOT}/classes:{ROOT}/deps/*",
        "com.codingame.gameengine.runner.Match", str(game), str(config["league"]), str(seed), case,
        *(bot if role == "submission" else statement(exam, role) for role in order),
    ]
    if config.get("backend") == "meanmax-legacy":
        command = [sys.executable, "-I", str(ROOT / "legacy_match.py"), str(game), str(seed),
                   *(bot if role == "submission" else statement(exam, role) for role in order)]
    before = cpu_counters()
    with (directory / "referee.log").open("wb") as log:
        subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, timeout=60, check=True)
    counters = {key: value - before[key] for key, value in cpu_counters().items() if key in before}
    result = load(game)
    if result.get("failCause") or not result.get("views"):
        raise ValueError(f"Referee failure in match {number}")
    scores = [result["scores"][str(i)] for i in range(len(order))]
    points = None
    if len(order) == 1:
        metadata = result.get("metadata") or "{}"
        if exam in {"blockout", "minesweeper"}:
            points = float(scores == [1])
        else:
            points = float((json.loads(metadata) if isinstance(metadata, str) else metadata).get("Points" if exam == "bender" else "points", 0))
        if not math.isfinite(points) or points < 0:
            raise ValueError("Invalid native optimization score")
    return {
        "seat_order": list(order), "submission_seat": placement, "scores": scores,
        "points": points, "timeout": native_timeout(result), "case": Path(case).name, "seed": seed, "views": len(result["views"]),
        "referee_cpu": counters,
        "replay": "game.json",
    }


def native_timeout(game):
    summaries = " ".join(filter(None, game.get("summaries", []))).lower()
    tooltips = ((tooltip.get("text") or "").strip().lower() for tooltip in game.get("tooltips", []))
    diagnostic = str((game.get("summaries", []), game.get("errors", {}))).lower()
    return ("timeout" in summaries or any(item in {"timeout", "timeout!"} for item in tooltips)
            or "timed out" in diagnostic or "in time" in diagnostic)


def solo_reward(exam, scores, points, target, *, timeout=False):
    if scores != [1] or (exam == "selenia" and timeout):
        return 0.0
    if exam in {"blockout", "minesweeper"}:
        return 1.0
    if exam == "bender":
        if points <= 0:
            raise ValueError("Successful Bender run has no program length")
        return min(1.0, target / points)
    return min(1.0, points / target)
