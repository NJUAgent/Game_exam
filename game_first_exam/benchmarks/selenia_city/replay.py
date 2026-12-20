"""Use the referee's KEY_FRAME events and the upstream ViewModule after grading."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

from video import browser_frames, canvas, trajectory

FPS = 15
HERE = Path(__file__).parent


def replay(instance, steps):
    scenario = Path("/native/config") / instance["env_id"]
    if hashlib.sha256(scenario.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != instance["scenario_sha256"]:
        raise ValueError("wrong Selenia map")
    with tempfile.TemporaryDirectory() as tmp:
        orders, result = Path(tmp) / "orders.txt", Path(tmp) / "native.json"
        orders.write_text("".join(s["action"] + "\n" for s in steps))
        subprocess.run(["java", "-cp", "target/classes:target/test-classes:target/dependency/*",
                        HERE / "GameExamMain.java", scenario, orders, result, "--views"],
                       cwd="/native", stdout=subprocess.DEVNULL, check=True, timeout=30)
        return json.loads(result.read_text())


def events(result, final):
    metrics = final["metrics"]
    if (result["score"] != metrics["native_score"] or result["months_completed"] != metrics["months_completed"]
            or (final["terminated"] and result["referee_verdict"] != metrics["referee_verdict"])):
        raise ValueError("replayed score, months or verdict differ from the graded run")
    return [json.loads(view.split("\n", 1)[1]) for view in result["views"]
            if view and view.startswith("KEY_FRAME ")]


def frames(root, info):
    instance = json.loads((HERE / "instance.json").read_text())
    final, steps = trajectory(Path("/data"), instance)
    views = events(replay(instance, steps), final)
    info.update(renderer="CodinGame ViewModule", keyframes=len(views), months=final["metrics"]["months_completed"])
    yield from browser_frames(root, lambda page: draw(page, root, views), (960, 540))


def draw(page, root, views):
    page.add_script_tag(url="/pixi6.js")
    page.add_script_tag(url="/viewer.js")
    assets = sorted(p.name for p in (root / "assets").iterdir()
                    if p.suffix in {".json", ".jpg", ".png", ".fnt"}
                    and p.name not in {"spritesheet.png", "Landing.png", "decollage.png", "Nasalization.png"})
    times = page.evaluate((HERE / "viewer.js").read_text(), [views, assets])
    # Preserve order and use the game's own interpolation. Compress idle days in long runs.
    speed = max(1, sum(times) * FPS / 360000)
    for i, duration in enumerate(times):
        count = max(1, round(duration * FPS / (1000 * speed)))
        for frame in range(count):
            yield canvas(page, i, (frame + 1) / count)
