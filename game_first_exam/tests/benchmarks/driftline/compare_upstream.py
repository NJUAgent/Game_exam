"""Compare an unmodified Git archive of Driftline with the sealed adapter, one tick at a time."""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BENCH = ROOT / "game_first_exam/benchmarks/driftline"
TASKS = ROOT / "game_first_exam/tasks/driftline"
sys.path[:0] = [str(BENCH), str(ROOT / "game_first_exam/runtime")]

from adapter import Adapter
from instance_schema import frozen


def compare(course, case, source):
    fixture = TASKS / f"driftline-{course}-i01-standard/solution/actions.json"
    controls = json.loads(fixture.read_text())
    if case == "recover":
        controls = (
            [[1, 0, 0, False, False]] * 900 + [[0, 0, 0, False, True]] + controls[:790]
        )
    elif case == "timeout":
        controls = [[0, 0, 0, False, False]] * 18000
    output = subprocess.check_output(
        [
            "node",
            "--no-warnings",
            "--experimental-transform-types",
            "--import",
            str(BENCH / "resolve.mjs"),
            "reference.mjs",
            course,
        ],
        input=json.dumps(controls).encode(),
        cwd=source,
    )
    rows = iter(output.splitlines())

    def check(game, _action):
        expected = json.loads(next(rows))
        actual = {key: game.row[key] for key in expected}
        assert actual == expected, (course, case, game.ticks, actual, expected)
        assert (game.status == "finished") == (expected["ms"] is not None)

    game = Adapter(frozen(course))
    try:
        check(game, None)
        first = game.step(json.dumps(controls[0]))
        assert first.reward == 0 and not first.terminated
        check(game, controls[0])
        for i in range(1, len(controls), 400):
            if game.status != "running":
                break
            game.advance(controls[i : i + 400], check)
        assert next(rows, None) is None
        if case == "finish":
            assert game.success()
        elif case == "recover":
            assert game.respawns and game.status == "running"
        else:
            assert game.status == "timeout" and game.metrics()["progress"] == 0
        print(
            course,
            case,
            game.ticks,
            game.status,
            "equal",
            game.metrics()["elapsed_ms"],
            game.respawns,
            game.splits,
            hashlib.sha256(output).hexdigest(),
            flush=True,
        )
    finally:
        game.close()


def main():
    if not __debug__:
        raise RuntimeError("Run this test with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "checkout",
        type=Path,
        help="local upstream Git clone containing the pinned commit",
    )
    args = parser.parse_args()
    pin = frozen("crossover")["engine_commit"]
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp)
        archive = source / "upstream.tar"
        subprocess.run(
            [
                "git",
                "-C",
                str(args.checkout),
                "archive",
                "-o",
                str(archive),
                pin,
                "src",
                "assets/track",
                "package.json",
            ],
            check=True,
        )
        with tarfile.open(archive) as tar:
            tar.extractall(source, filter="data")
        shutil.copyfile(
            Path(__file__).with_name("reference.mjs"), source / "reference.mjs"
        )
        native = BENCH / "native"
        files = [p for p in native.rglob("*") if p.is_file()]
        assert files
        for path in files:
            assert (
                path.read_bytes() == (source / path.relative_to(native)).read_bytes()
            ), path
        print("upstream", pin, "unchanged", len(files), flush=True)
        for course in ("crossover", "showcase"):
            assert (
                frozen(course)["seed"] == 0 and frozen(course)["engine_commit"] == pin
            )
            for case in ("finish", "recover", "timeout"):
                compare(course, case, source)


if __name__ == "__main__":
    main()
