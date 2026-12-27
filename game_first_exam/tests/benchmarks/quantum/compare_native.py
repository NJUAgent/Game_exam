"""Offline comparison with the pinned release and lockfile-matched Lodash tarballs."""

import argparse
import base64
import hashlib
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
EXAM = HERE.parents[2]
BENCH = EXAM / "benchmarks/quantum"
REVISION = "531710c7b2eff76f61ea2afc036398abf4741b34"
ARCHIVE = "e8865f41ca1ccb85b06d8bb65e3ad5dff4acd83729a2b305b7ec1f064c70ec17"
MODULES = ("drag_and_drop", "stock", "simulation", "winning_status", "const", "print", "config", "tile",
           "tensor/direction", "tensor/polarization", "tensor/tensor", "tensor/full")
sys.path[:0] = [str(BENCH), str(EXAM / "runtime")]
from adapter import Board


def prepare(source, lodash, dest):
    if hashlib.sha256(source.read_bytes()).hexdigest() != ARCHIVE:
        raise ValueError("Unexpected Quantum Game archive")
    top = "quantum-game-" + REVISION + "/"
    with tarfile.open(source) as archive:
        lockfile = json.load(archive.extractfile(top + "package-lock.json"))
        integrity = "sha512-" + base64.b64encode(hashlib.sha512(lodash.read_bytes()).digest()).decode()
        if integrity != lockfile["dependencies"]["lodash"]["integrity"]:
            raise ValueError("Lodash does not match the pinned release")
        with tarfile.open(lodash) as package:
            (dest / "lodash.cjs").write_bytes(package.extractfile("package/lodash.js").read())
        for name in MODULES:
            text = archive.extractfile(top + "js/" + name + ".js").read().decode()
            # Node needs explicit module extensions. No browser or audio is required.
            text = text.replace("import _ from 'lodash';", "import _ from './lodash.cjs';")
            text = text.replace("import d3 from 'd3';", "const d3 = globalThis.d3;")
            text = text.replace("import {SoundService} from './sound_service';", "const SoundService = {playThrottled() {}};")
            text = re.sub(r"from '[.]+/(?:tensor/)?(\w+)'", r"from './\1.mjs'", text)
            if name == "config":
                text = "const document = {URL: ''};\n" + text
            (dest / (Path(name).name + ".mjs")).write_text(text)


def sample_edits(recipe, rng):
    empty = [(x, y) for y, row in enumerate(recipe["grid"])
             for x, symbol in enumerate(row) if symbol == "."]
    occupied = [(x, y) for y, row in enumerate(recipe["grid"])
                for x, symbol in enumerate(row) if symbol != "."]
    (x, y), (u, v) = rng.sample(empty, 2)
    i, j = rng.choice(occupied)
    kind = rng.choice([k for k, count in recipe["stock"].items() if count])
    return [
        f"place {kind} {x} {y}", f"rotate {x} {y}", f"move {x} {y} {x} {y}",
        f"move {x} {y} {i} {j}", f"move {x} {y} {u} {v}", f"rotate {u} {v}",
        f"place {kind} {u} {v}", f"return {u} {v}", f"place {kind} {x} {y}",
        f"move {x} {y} -1 0", f"place {kind} {i} {j}", f"rotate {i} {j}",
        f"place {kind} {u} {v}", f"rotate {u} {v}", f"return {u} {v}",
    ]


def cases():
    rng = random.Random(33)
    boards = json.loads((BENCH / "boards.json").read_text())
    for family, puzzles in boards.items():
        solution = EXAM / "tasks/quantum" / f"quantum-{family}-i01-standard/solution/route.json"
        route = iter(json.loads(solution.read_text()))
        for index, recipe in enumerate(puzzles):
            if index:
                assert next(route) == "fire"
            board = Board(recipe)
            yield board.rows(), "opening", board.stock.copy(), None
            for action in sample_edits(recipe, rng):
                board.edit(action)
                yield board.rows(), "sample", board.stock.copy(), action
            assert board.rows() == recipe["grid"] and board.stock == recipe["stock"]
            for action in route:
                if action == "fire":
                    yield board.rows(), "solution", board.stock.copy(), action
                    break
                assert board.edit(action)
                yield board.rows(), "edit", board.stock.copy(), action
            else:
                raise AssertionError("Reference solution did not fire")
        assert next(route, None) is None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("lodash", type=Path)
    args = parser.parse_args()
    grids, kinds, stocks, actions = zip(*cases())
    assert kinds.count("opening") == kinds.count("solution") == 32
    with tempfile.TemporaryDirectory() as directory:
        prepare(args.source, args.lodash, Path(directory))
        lines = "".join(json.dumps(grid) + "\n" for grid in grids)
        raw = subprocess.check_output(["node", str(BENCH / "engine.mjs")], input=lines, text=True)
        observed = list(map(json.loads, raw.splitlines()))
        assert len(observed) == len(grids)
        payload = json.dumps(list(zip(grids, kinds, observed, stocks, actions)))
        subprocess.run(["node", str(HERE / "compare_native.mjs"), directory, str(BENCH)],
                       input=payload, text=True, check=True)


if __name__ == "__main__":
    main()
