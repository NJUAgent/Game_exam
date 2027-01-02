"""Feed the sealed numeric trajectory to FLE's original Inspect scorer."""
import hashlib
import json
import math
import re

from instance_schema import PROFILES_BY_TASK
from repl_source import validate_source


def count(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0 and int(value) == value


def measured_windows(raw, task_key):
    """Keep only target and recipe-specific automatic items. Inventory and crafting never count."""
    _, target, inputs = PROFILES_BY_TASK[task_key]
    if not isinstance(raw, list) or not raw:
        raise ValueError("Missing FLE holdout windows")
    return [{"ticks": row["ticks"], "units": row["dynamic"].get(target, 0),
             "inputs": {key: row["dynamic"].get(key, 0) for key in inputs}} for row in raw]


def diagnostics(steps, task_key):
    """Audit the native increasing-window loop. Never join windows across submissions."""
    difficulty, target, inputs = PROFILES_BY_TASK[task_key]
    peaks = dict.fromkeys(inputs, 0)
    sustained = None
    ticks = []
    for step in steps:
        windows = step["windows"]
        if not isinstance(windows, list) or not windows:
            raise ValueError("Missing FLE measurement")
        best = 0
        for index, window in enumerate(windows):
            units, items, duration = window["units"], window["inputs"], window["ticks"]
            if (not count(units) or type(duration) is not int or duration != 3600
                    or not isinstance(items, dict) or set(items) != set(inputs)
                    or any(not count(n) for n in items.values())):
                raise ValueError("Invalid FLE measurement")
            if (units > best) != (index + 1 < len(windows)):
                raise ValueError("Incomplete or extra FLE windows")
            if index:
                sustained = max(sustained or 0, min(best, units))
            best = max(best, units)
            ticks.append(duration)
            for key in inputs:
                peaks[key] = max(peaks[key], items[key])
        if best != step["reward"]:
            raise ValueError("FLE measurement disagrees with reward")
    return {"difficulty": difficulty, "target": target, "window_count": len(ticks),
            "min_window_ticks": min(ticks, default=None), "max_window_ticks": max(ticks, default=None),
            "best_consecutive_units": sustained, "intermediate_peaks": peaks,
            "error_steps": [s["number"] for s in steps if s["error_occurred"]]}


def throughput(steps):
    best = 0
    for step in steps:
        value = step["reward"]
        if not count(value) or step["terminated"] is not (value >= 16):
            raise ValueError("FLE throughput and goal flag disagree")
        if step["truncated"] is not False:
            raise ValueError("Unexpected native truncation")
        best = max(best, value)
    return {"peak_automatic_units": best}


# Input quantities for 80 finished items. Include the full recipe tree, with
# co-products/batches accounted for (e.g. two red magazines per craft).
MATERIALS = {
    "steel-plate": {"iron-ore": 400, "iron-plate": 400},
    "engine-unit": {"iron-ore": 720, "iron-plate": 720, "steel-plate": 80,
                    "iron-gear-wheel": 80, "pipe": 160},
    "logistic-science-pack": {"iron-ore": 440, "iron-plate": 440, "copper-ore": 120,
                              "copper-plate": 120, "copper-cable": 240, "electronic-circuit": 80,
                              "iron-gear-wheel": 120, "inserter": 80, "transport-belt": 80},
    "piercing-rounds-magazine": {"iron-ore": 520, "iron-plate": 520, "steel-plate": 40,
                                 "copper-ore": 80, "copper-plate": 80, "firearm-magazine": 80},
    "military-science-pack": {"iron-ore": 460, "iron-plate": 460, "steel-plate": 20,
                              "copper-ore": 40, "copper-plate": 40, "firearm-magazine": 40,
                              "piercing-rounds-magazine": 40, "grenade": 40, "coal": 400,
                              "stone": 800, "stone-brick": 400, "stone-wall": 80},
}


def judge_items(task_key):
    target = PROFILES_BY_TASK[task_key][1]
    return [target, *MATERIALS[target]]


def sustained(units):
    return min(sum(units) / 80, sum(min(n, 12) for n in units) / 60)


def assessment(steps, trial, task_key):
    """Recompute the three terms from exact, non-overlapping, post-control windows."""
    target, *inputs = judge_items(task_key)
    keys = {target, *inputs}
    if (not isinstance(trial, dict) or set(trial) != {"start", "buildings", "windows"}
            or not count(trial["start"]) or not count(trial["buildings"])
            or not isinstance(trial["windows"], list) or len(trial["windows"]) != 8):
        raise ValueError("Invalid end-of-episode factory test")
    rows = trial["windows"]
    for n, row in enumerate(rows, 1):
        if (not isinstance(row, dict) or set(row) != {"tick", "intact", "empty"}
                or row["tick"] != trial["start"] + 3600 * n):
            raise ValueError("Missing or mistimed factory sample")
        for side in ("intact", "empty"):
            flow = row[side]
            if not isinstance(flow, dict) or set(flow) != keys or not all(map(count, flow.values())):
                raise ValueError("Invalid factory production counters")
    intact = [r["intact"][target] for r in rows[:5]]
    empty = [r["empty"][target] for r in rows[3:]]
    supplied = {item: sum(r["empty"][item] for r in rows[3:]) for item in inputs}
    replenished = min(1, *(supplied[k] / need for k, need in MATERIALS[target].items()))
    peak = throughput(steps)["peak_automatic_units"]
    # Native holdouts are the legacy peak. Include the untouched final factory
    # so a line that first reaches quota just after hand-in is not penalized.
    peak_points = 10 * min(1, max(peak, *intact) / 16)
    intact_points = 20 * sustained(intact)
    empty_points = 70 * min(sustained(empty), replenished)
    return {"peak_automatic_units": peak, "peak_points": peak_points,
            "intact_points": intact_points, "automatic_points": empty_points,
            "exam_score": peak_points + intact_points + empty_points,
            "trace_sha256": trace_hash([steps, trial])}


def validate(episode, task, expected_initial, *, failed=False):
    if (episode["task"] != task.task_key or episode["sealed"] is not (not failed)
            or (failed and (not isinstance(episode["fault"], str) or not episode["fault"]))
            or (not failed and episode["fault"] is not None)):
        raise ValueError("Unsealed, mismatched or failed FLE episode")
    if (not isinstance(expected_initial, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_initial)
            or episode.get("initial_state_sha256") != expected_initial):
        raise ValueError("FLE initial observation does not match the frozen instance")
    steps = episode["steps"]
    if task.trajectory_length != 64 or not isinstance(steps, list) or len(steps) > task.trajectory_length:
        raise ValueError("Invalid trajectory budget")
    variables = set()
    for n, step in enumerate(steps, start=1):
        if (not isinstance(step, dict) or type(step["number"]) is not int or step["number"] != n
                or not isinstance(step["code"], str)
                or hashlib.sha256(step["code"].encode()).hexdigest() != step["code_sha256"]):
            raise ValueError("Invalid step trace")
        variables.update(validate_source(step["code"], variables))
        for key in ("reward", "production_score", "automated_production_score"):
            if type(step[key]) not in (int, float) or not math.isfinite(step[key]):
                raise ValueError(f"Invalid {key}")
        if any(type(step[k]) is not bool for k in ("terminated", "truncated", "error_occurred")):
            raise ValueError("Invalid native step flags")
    throughput(steps)
    diagnostics(steps, task.task_key)
    return steps


def grade(episode, output, task_key, expected_initial):
    from fle.eval.inspect.eval_set import create_throughput_task
    from fle.eval.inspect.integration.solver import TrajectoryData
    from fle.eval.tasks.task_definitions.lab_play.throughput_tasks import get_throughput_task
    from inspect_ai import eval as evaluate
    from inspect_ai.solver import solver
    from inspect_ai.util import store_as

    task = get_throughput_task(task_key)
    if task.quota != 16 or task.holdout_wait_period != 60:
        raise ValueError("Unexpected native quota or holdout period")
    steps = validate(episode, task, expected_initial)

    @solver
    def recorded_trajectory():
        async def solve(state, generate):
            trajectory = store_as(TrajectoryData)
            trajectory.scores = [step["production_score"] for step in steps]
            trajectory.total_steps = len(steps)
            trajectory.final_score = trajectory.scores[-1] if steps else 0.0
            trajectory.production_score = trajectory.final_score
            return state
        return solve

    evaluation = create_throughput_task(task.task_key, target=task.quota, solver=recorded_trajectory())
    log, = evaluate(evaluation, model="mockllm/model", log_dir=str(output / "inspect"),
                    log_realtime=False, display="none")
    if log.status != "success" or not log.samples or log.samples[0].error:
        raise RuntimeError("FLE Inspect grading failed (see the verifier Inspect log)")
    score, = log.samples[0].scores.values()
    if not score.metadata or score.metadata.get("has_error") is not False:
        raise ValueError("Upstream scorer did not return a valid trajectory score")
    m = assessment(steps, episode["factory_test"], task_key)
    rewards = {"fle_inspect_score": float(score.value),
               f"{task_key.removesuffix('_throughput')}_goal_reached": int(m["exam_score"] == 100)}
    rewards.update({k: v for k, v in m.items() if k != "trace_sha256"})
    return rewards


def trace_hash(steps):
    return hashlib.sha256(json.dumps(steps, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()).hexdigest()


def validate_metrics(final, instance):
    m = final["metrics"]
    parts = {"peak_points": 10, "intact_points": 20, "automatic_points": 70}
    if (set(m) != {"peak_automatic_units", "exam_score", "trace_sha256", *parts}
            or not re.fullmatch("[0-9a-f]{64}", m["trace_sha256"])
            or not count(m["peak_automatic_units"]) or type(m["exam_score"]) not in (int, float)
            or any(type(m[k]) not in (float, int) or not 0 <= m[k] <= cap for k, cap in parts.items())
            or m["exam_score"] != sum(m[k] for k in parts)
            or final["success"] != (m["exam_score"] == 100)
            or final["reason"] not in ("agent_finished", "step_limit", "time_limit")):
        raise ValueError("Invalid closed-factory production results")
