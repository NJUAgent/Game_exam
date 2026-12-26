"""Run one Solo submission or a paired match from two trusted sealed records."""

import argparse
import json
import math
from pathlib import Path
from adapter import ROOT, PROTOCOL, digest, play, valid
from metric_rules import PAIRS, SOLO, score
from render import render


def load(record):
    raw = record.read_bytes()
    obj = json.loads(raw)
    if (
        obj["protocol"] != PROTOCOL
        or obj["sealed"] is not True
        or obj["sha256"] != digest(obj["source"].encode())
    ):
        raise ValueError("invalid seal")
    clock = obj["clock"]
    if (
        obj["trial"] != clock["trial"]
        or not all(type(t) in (int, float) and math.isfinite(t)
                   for t in (clock["started"], clock["ended"], obj["accepted"]))
        or not clock["started"] <= obj["accepted"] <= clock["ended"]
        or obj["accepted"] >= clock["started"] + 1800
        or type(obj["practice_ticks"]) is not int
        or not 0 <= obj["practice_ticks"] <= 450000
    ):
        raise ValueError("bad clock or practice evidence")
    if not valid(obj["source"]):
        raise ValueError("invalid controller")
    return obj


def run(entries, out):
    paired = len(entries) == 2
    if len(entries) not in (1, 2):
        raise ValueError("need one or two submissions")
    out.mkdir(parents=True, exist_ok=False)
    sources = [e["source"] for e in entries]
    manifest = [
        {k: e[k] for k in ("trial", "sha256", "instance_sha256")} for e in entries
    ]
    if len({e["instance_sha256"] for e in entries}) != 1:
        raise ValueError("incompatible instances")
    if (
        digest((ROOT / "duel-ladder.json").read_bytes())
        != "9fea600f1949142ff5151dd80093635619d2038385060234de2784e58b1a653c"
    ):
        raise ValueError("scenario mismatch")
    if paired and entries[0]["trial"] == entries[1]["trial"]:
        raise ValueError("pair requires independent trial IDs")
    rows = []
    for i, (seed, seat, bot) in enumerate(PAIRS if paired else SOLO):
        folder = out / f"game-{i + 1:02}"
        folder.mkdir()
        r = play(
            sources,
            seed=seed,
            seat=seat,
            bot=bot,
            paired=paired,
            out=str(folder.resolve()),
        )
        render(folder, r)
        r["artifacts"] = {
            p.name: digest(p.read_bytes()) for p in sorted(folder.iterdir())
        }
        rows.append(r)
        (folder / "match.json").write_text(
            json.dumps(dict(r, entries=manifest), indent=2)
        )
        print(folder.name, r["end"], r["winner"], r["ticks"], flush=True)
    result = dict(
        protocol=PROTOCOL, entries=manifest, games=rows, scores=score(rows, paired)
    )
    (out / "event.json").write_text(json.dumps(result, indent=2))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("records", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(run([load(p) for p in args.records], args.out)["scores"])
