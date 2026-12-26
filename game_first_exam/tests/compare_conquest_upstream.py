"""Offline parity check. Supply the pinned upstream Git checkout, never a participant's code."""
import argparse
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "benchmarks/conquest"))
from adapter import ROOT, duel
from instance_schema import SEEDS
from metric_rules import validate_result
from replay import frames, topology, require


def sources(repo, dest):
    release = json.loads((ROOT / "SOURCE.json").read_bytes())
    revision = release["commit"]

    def git(*args):
        return subprocess.check_output(["git", "-C", repo, *args])

    prefix = "Conquest/src/"
    tournament = "Conquest-Tournament/src/conquest/tournament/run/ConquestFightRound.java"
    files = git("ls-tree", "-r", "--name-only", revision, prefix, tournament).decode().splitlines()
    names = {name.split("/src/", 1)[1]: name for name in files if name.endswith(".java")}
    vendored = ROOT / "native"
    require(set(names) == {str(p.relative_to(vendored)) for p in (vendored / "conquest").rglob("*.java")},
            "upstream Java selection differs")
    for name, path in names.items():
        blob = git("show", f"{revision}:{path}")
        require(blob == (vendored / name).read_bytes(), f"modified engine file: {name}")
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blob)
    require(git("show", f"{revision}:LICENCE") == (vendored / "LICENCE").read_bytes(), "license mismatch")
    print(json.dumps(dict(commit=revision, java_files=len(names))))


def compare(repo, tmp):
    original = tmp / "upstream"
    sources(repo, original)
    for label, tree in (("upstream", original), ("vendored", ROOT / "native")):
        classes = tmp / label / "classes"
        classes.mkdir(parents=True)
        subprocess.run(["javac", "-encoding", "UTF-8", "-d", classes, ROOT / "native/Match.java",
                        ROOT / "ReplayFrames.java", *sorted((tree / "conquest").rglob("*.java"))], check=True)
    script = BASE / "tasks/conquest/conquest-smoke-i01-standard/solution/solve.sh"
    oracle = script.read_bytes().split(b"<<'BOT'\n")[1].split(b"\nBOT\n")[0] + b"\n"
    builtin = (ROOT / "practice_bot.js").read_bytes()
    idle = (ROOT / "kit/starter.js").read_bytes()
    cases = [(seed, pair) for seed in SEEDS for pair in ([oracle, builtin], [builtin, oracle])]
    cases.append((SEEDS[0], [idle, idle]))
    for i, (seed, bots) in enumerate(cases):
        observed = []
        for label in ("upstream", "vendored"):
            folder = tmp / label
            os.environ["CONQUEST_CLASSES"] = str(folder / "classes")
            replay = folder / "match.log.gz"
            game = duel(bots, seed, replay)
            require(not game["faults"], "test strategy fault")
            validate_result(game)
            raw = gzip.decompress(replay.read_bytes())
            layout = topology(raw.decode().splitlines())
            initial, steps = frames(game, raw, layout["edges"], folder)
            # Includes both players' observations and replies, every map and the native end record.
            observed.append((raw, initial, steps, game))
        require(observed[0] == observed[1], f"divergent transcript, state or outcome for case {i}")
        print(json.dumps(dict(case=i, seed=seed, rounds=game["rounds"], steps=len(steps),
                              outcome=game["winner"], reason=game["reason"], replay=game["replay_sha256"])))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    with tempfile.TemporaryDirectory() as directory:
        compare(parser.parse_args().upstream, Path(directory))
