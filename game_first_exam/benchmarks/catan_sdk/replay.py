"""Feed checked SDK game logs to the offline Catan Bot Arena viewer."""
import json
from pathlib import Path

from video import browser_frames
from match_evidence import folder

FPS = 6


def matches(evidence):
    for row in map(json.loads, (evidence / "results.jsonl").read_text().splitlines()):
        if row.get("invalid"):
            continue
        directory = folder(evidence, row["group"], row["seed"], row["seat"])
        yield directory / (row["game_id"] + ".jsonl")


def frames(root, info):
    logs = list(matches(Path("/evidence")))
    if not logs:
        raise ValueError("no complete Catan matches")
    info.update(renderer="Catan Bot Arena", games=len(logs), sampled=True)
    yield from browser_frames(root, lambda page: draw(page, logs), (1152, 720))


def draw(page, logs):
    # Cover every completed match, including setup and the last board. Keep all
    # original events in evidence for single-game playback at full resolution.
    budget = max(2, 1440 // len(logs))
    for path in logs:
        page.goto("http://replay.invalid/viewer")
        page.locator('input[type="file"]').first.set_input_files(path)
        slider = page.locator('input[type="range"]')
        last = int(slider.get_attribute("max"))
        page.wait_for_function("document.querySelectorAll('svg').length > 0")
        positions = sorted({round(last * i / (budget - 1)) for i in range(budget)})
        for pos in positions:
            slider.evaluate("""async (input, value) => {
                const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
                set.call(input, value);
                input.dispatchEvent(new Event('input', {bubbles:true}));
                await new Promise(requestAnimationFrame);
                if (Number(input.value) !== value) throw Error('Catan viewer did not advance');
            }""", pos)
            yield page.screenshot(type="jpeg", quality=90)
