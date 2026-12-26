"""Compare a trusted speed-mode recording with an independent upstream keyboard run."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path

from playwright.sync_api import sync_playwright

# No bridge, adapter, verifier, arena patches or submitted code in this page.
# Hold the browser scheduler and pin only the clock, random stream and user settings.
BOOT = """
({map, seed}) => {
  Date.now = () => seed;
  window.requestAnimationFrame = () => 0;
  let state = 73;
  Math.random = () => ((state = (1664525 * state + 1013904223) >>> 0) / 2**32);
  localStorage.setItem('feiche3d.v1', JSON.stringify({
    map, mode:'speed', laps:2, skin:0, diff:1, quality:'low'
  }));
}
"""
START = """
fields => {
  const g = window.game;
  g.startRace();
  const keys = ['ArrowUp','ArrowDown','ArrowLeft','ArrowRight',
                'ShiftLeft','KeyW','ControlLeft','KeyR'];
  let tick = 0, last = 0;
  const sample = reset => [
    fields.map(k => g.player[k]), g.raceTime, reset,
    g.racers.filter(r => !r.isPlayer).map(r =>
      [r.x,r.y,r.z,r.h,r.s,r.d,r.progress,+r.finished,r.finishTime]),
    g.standings.map(r => r.slot),g.firstFinish,g.resultShown
  ];
  window.advanceReference = masks => JSON.stringify(masks.map(mask => {
    if (g.player.finished || g.resultShown) throw Error('extra input after terminal');
    keys.forEach((code,i) => {
      if ((last ^ mask) & (1<<i)) {
        const type = mask & (1<<i) ? 'keydown' : 'keyup';
        window.dispatchEvent(new KeyboardEvent(type, {code}));
      }
    });
    last = mask;
    const input = g.input.frame();
    const reset = input.resetPressed && g.state === 'race';
    g.time = ++tick / 60;
    g.step(1/60, input);
    g.updateCamera(1/60);
    return sample(reset);
  }));
  return JSON.stringify([g.map.id,g.track.length,g.player.slot,
    g.racers.map(r => [r.name,r.skill??0,r.startDelay??0,r.nitroCd??0,r.personal??0]),
    sample(false)]);
}
"""


def compare(html, root):
    source = json.loads(Path(__file__).with_name("SOURCE.json").read_text())
    digest = hashlib.sha256(html.read_bytes()).hexdigest()
    if digest != source["runtime_sha256"]:
        raise ValueError("independent upstream build differs")
    final = json.loads((root / "final.json").read_text())
    road = json.loads((root / "road.json").read_text())
    with gzip.open(root / "race.jsonl.gz", "rt") as stream:
        records = [json.loads(line) for line in stream]
    if (len(records) != final["steps"] + 1 or final["return"] != 0 or final["seed"] != 2026
            or road["html"] != digest or not final["result_valid"] or not final["steps"]):
        raise ValueError("need a complete native race")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=[
            "--disable-dev-shm-usage", "--use-angle=vulkan", "--enable-features=Vulkan",
            "--ignore-gpu-blocklist",
        ])
        page = browser.new_page(viewport=dict(width=960, height=540), offline=True)
        settings = json.dumps(dict(map=road["map"], seed=final["seed"]))
        page.add_init_script("(" + BOOT + ")(" + settings + ")")
        page.goto(html.resolve().as_uri())
        page.wait_for_function("window.game?.track && !game.loading && game.racers.length===6",
                               polling=60, timeout=150000)
        family, length, slot, grid, initial = json.loads(page.evaluate(START, road["fields"]))
        if (family, length, slot, grid) != (road["map"], road["length"], 3, road["grid"]):
            raise ValueError("grid or course differs")
        rows = [initial]
        for start in range(1, len(records), 512):
            keys = [r[1] for r in records[start:start + 512]]
            rows.extend(json.loads(page.evaluate("keys => advanceReference(keys)", keys)))
        browser.close()
    for tick, (record, ref) in enumerate(zip(records, rows, strict=True)):
        number, _, row = record
        observed = [row[:29], row[29], row[30], [r[:9] for r in row[35]], *row[36:39]]
        if tick == 0:
            # At grid load the bridge alone initializes AI visual world poses.
            # Compare speed, arc distance, progress and finish, then all nine fields from tick 1.
            for side in (ref, observed):
                side[3] = [r[4:] for r in side[3]]
        if number != tick or observed != ref:
            for i, (got, expected) in enumerate(zip(observed, ref)):
                if got != expected:
                    raise ValueError(f"tick {tick}, group {i}: {got} != {expected}")
            raise ValueError(f"nonconsecutive tick {number}")
    finished = bool(rows[-1][0][12])
    status = "finished" if finished else "grace_expired" if rows[-1][-1] else "timeout"
    if (status != final["metrics"]["end_reason"] or finished != final["success"]
            or (status == "timeout" and final["steps"] != 18181)):
        raise ValueError("terminal result differs")
    return dict(map=family, inputs=final["steps"], states=len(rows), seed=final["seed"],
                terminal=status, return_value=final["return"], differences=0, upstream=digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path, help="qq-speed/dist/index.html from the pinned source")
    parser.add_argument("data", type=Path, nargs="+", help="trusted artifacts/data directories")
    args = parser.parse_args()
    for directory in args.data:
        print(json.dumps(compare(args.html, directory)), flush=True)
