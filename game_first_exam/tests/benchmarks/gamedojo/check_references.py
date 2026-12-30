"""Compare each frozen controller with a second, independently reset native game."""
import argparse
import base64
import functools
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import tempfile

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "runtime"), str(ROOT / "benchmarks/gamedojo")]

from adapter import Adapter
from bossbench.compact import make_compact_env
from bossbench.policy_env import make_policy_env
from config_schema import register_instance_schema
from encoding import state_hash
from grade import grade
import instance_schema
from metric_rules import validate_metrics


def check_observation(engine, native, pixels, *, check_png=False):
    fingerprint = engine.fingerprint()
    assert fingerprint == state_hash(native.unwrapped.snap["state"])
    assert np.array_equal(engine.frame(), pixels)
    if check_png:
        observation = engine.observe()
        assert set(observation) == {"image_png_base64"}
        payload = base64.b64decode(observation["image_png_base64"])
        assert np.array_equal(np.asarray(Image.open(io.BytesIO(payload))), pixels)
        assert engine.fingerprint() == fingerprint
    return fingerprint


def check_grade(data, records, metrics):
    """Use actual observations, rewards and native outcomes in a winning trial fixture."""
    steps = len(records) - 1
    final = {
        "schema": data["protocol"], "finalized": True, "instance_sha256": records[0]["instance_sha256"],
        "initial_state_sha256": data["initial_state_sha256"], "max_steps": data["max_steps"],
        "benchmark": data["benchmark"], "env_id": data["env_id"], "seed": data["seed"],
        "steps": steps, "return": sum(row["reward"] for row in records[1:]), "elapsed_seconds": 0.0,
        "budget_exhausted": steps == data["max_steps"], "terminated": True, "truncated": False,
        "reason": "native_terminated", "end_source": "native", "result_valid": True,
        "invalid_actions": 0, "sim_error": 0, "error_category": None, "error": None,
        "success": True, "metrics": metrics,
    }
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "episode.jsonl"
        path.write_text("".join(json.dumps(row) + "\n" for row in [*records, {"event": "final", **final}]))
        verify = functools.partial(validate_metrics, episode_path=path)
        assert grade(final, data, verify)["primary_score"] == 1.0
        altered = {**final, "metrics": {**metrics, "boss_damage": 0}}
        try:
            grade(altered, data, verify)
        except ValueError as exc:
            assert "boss_damage" in str(exc)
        else:
            raise AssertionError("accepted a zero-damage win")


def run(task, assets):
    data = json.loads((task / "tests/instance.json").read_text())
    assert data == json.loads((task / "environment/sim/instance.json").read_text())
    actions = json.loads((task / "solution/actions.json").read_text())
    instance_hash = hashlib.sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    records = [{"event": "start", "instance_sha256": instance_hash}]
    make = make_compact_env if data["action_mode"] == "compact" else make_policy_env
    native = make(data["case_id"], time_mode=data["time_mode"], difficulty=data["difficulty"])
    engine = Adapter(data, assets)
    try:
        pixels, _ = native.reset(seed=data["seed"])
        assert not engine.success()
        assert check_observation(engine, native, pixels, check_png=True) == data["initial_state_sha256"]
        schema = engine.spec()["action_schema"]
        for steps, command in enumerate(actions, 1):
            assert steps <= data["max_steps"]
            assert len(command) <= schema["max_length"] and re.fullmatch(schema["pattern"], command)
            pixels, reward, terminated, truncated, _ = native.step(command)
            event = engine.step(command)
            assert (event.reward, event.terminated, event.truncated) == (reward, terminated, truncated)
            fingerprint = check_observation(engine, native, pixels, check_png=terminated or truncated)
            records.append({"event": "step", "step": steps, "action": command, "request_id": str(steps),
                            "reward": reward, "state_sha256": fingerprint})
            if terminated or truncated:
                break
        metrics = engine.metrics()
        assert engine.success() and terminated and not truncated, (task.name, metrics)
        assert metrics["boss_damage"] == native.unwrapped.verifier()["boss_damage"] == 1
        check_grade(data, records, metrics)
        print(json.dumps({"task": task.name, "steps": steps, "metrics": metrics}), flush=True)
    finally:
        engine.close()
        native.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pattern", nargs="?", default="*-standard")
    parser.add_argument("--assets", type=Path)
    args = parser.parse_args()
    tasks = sorted((ROOT / "tasks/gamedojo").glob(args.pattern))
    if not tasks:
        parser.error("The supplied pattern matched no tasks")
    register_instance_schema(instance_schema)
    for item in tasks:
        run(item, args.assets)


if __name__ == "__main__":
    main()
