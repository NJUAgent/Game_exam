"""Render trusted room snapshots only after verifying every tick of the graded episode."""
import json
from pathlib import Path

from video import browser_frames, canvas, digest, trajectory

FPS = 12
HERE = Path(__file__).parent


def verify(lines, initial, steps):
    rows = [json.loads(line) for line in lines]
    if [digest(r["state"]) for r in rows] != [initial, *(s["state_sha256"] for s in steps)]:
        raise ValueError("Screeps replay differs from the original episode")
    return [r["objects"] for r in rows], rows[0]["state"]


def frames(root, info):
    instance = json.loads((HERE / "instance.json").read_text())
    _, steps = trajectory(Path("/data"), instance)
    with Path("/data/room.jsonl").open() as log:
        views, initial = verify(log, instance["initial_state_sha256"], steps)
    info.update(renderer="@screeps/renderer", verified_ticks=len(steps))
    yield from browser_frames(root, lambda page: draw(page, root, views, initial), (800, 600))


def draw(page, root, views, initial):
    page.add_script_tag(url="/renderer.js")
    page.add_script_tag(url="/renderer-metadata.js")
    assets = {p.stem: p.name for p in root.iterdir() if p.suffix in {".png", ".svg", ".jpg"}}
    page.evaluate((HERE / "viewer.js").read_text(), [views, assets, initial])
    for i in range(len(views)):
        yield canvas(page, i, 1)
