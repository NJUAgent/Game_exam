"""Local CREATE service and separate offline grading regression without Docker."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import imageio.v2 as imageio

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "benchmarks/create"
RUNTIME = ROOT / "runtime"
sys.path[:0] = [str(RUNTIME), str(BENCH)]
from adapter import Adapter
import instance_schema
from config_schema import register_instance_schema
from server import Game, InvalidAction


def check(task, root):
    sim = json.loads((task / "environment/sim/instance.json").read_text())
    actions = json.loads((task / "solution/actions.json").read_text())
    evidence = root / "data"
    session = Game.open(Adapter, sim, None, evidence)
    try:
        initial = session.observe()
        assert initial["step"] == 0
        try:
            session.submit(dict(expected_step=0, action="40 0 0", request_id="bad-index"))
        except InvalidAction:
            assert session.observe()["step"] == 0
        else:
            raise AssertionError("invalid tool index accepted")
        for step, action in enumerate(actions):
            obs = session.submit(dict(expected_step=step, action=action, request_id=str(step)))
            assert obs["step"] == step + 1
            assert obs["done"] == (step == len(actions) - 1)
        events = [json.loads(line) for line in (evidence / "episode.jsonl").read_text().splitlines()]
        assert [event["action"] for event in events if event["event"] == "step"] == actions
        with imageio.get_reader(str(evidence / "replay.mp4")) as video:
            frames = video.count_frames()
            assert frames == len(actions) + 1
            assert video.get_data(0).shape == (1024, 1024, 3)
    finally:
        if session.adapter:
            session.adapter.close()

    # Recreate the grader's source layout. No simulator, controls or engine
    # modules are imported into the grading process.
    grader = root / "grader"
    grader.mkdir()
    for source in [RUNTIME / "grade.py", RUNTIME / "config_schema.py", RUNTIME / "reducers.py",
                   BENCH / "metric_rules.py", BENCH / "instance_schema.py"]:
        shutil.copyfile(source, grader / source.name)
    output = root / "score"
    subprocess.run([sys.executable, "-E", "-S", str(grader / "grade.py"),
                    "--instance", str(task / "tests/instance.json"),
                    "--evidence", str(evidence / "final.json"), "--output", str(output)],
                   cwd=grader, check=True)
    result = json.loads((output / "metrics.json").read_text())
    assert result["result_valid"] and result["primary_score"] == 100
    assert result["reason"] == "native_terminated" and result["steps"] == len(actions)
    assert result["return"] == sum(row["reward"] for row in events if row["event"] == "step")
    print(task.name, result["steps"], frames, result["primary_score"], result["return"])


if __name__ == "__main__":
    register_instance_schema(instance_schema)
    tasks = sorted((ROOT / "tasks/create").glob("*/task.toml"))
    assert len(tasks) == 4
    for path in tasks:
        with TemporaryDirectory() as work:
            check(path.parent, Path(work))
