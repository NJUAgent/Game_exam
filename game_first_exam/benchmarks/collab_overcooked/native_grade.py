"""Run the pinned upstream evaluation on a single sealed episode."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def episode_status(log, order, cutoff):
    data = json.loads(log.read_bytes())
    ticks = data["total_timestamp"]
    if (not isinstance(ticks, list) or not ticks or len(ticks) > 120
            or any(type(t) is not int for t in ticks) or ticks != list(range(len(ticks)))
            or len(data["content"]) != len(ticks)
            or data["total_order_finished"] not in ([], [order])):
        raise ValueError(f"Invalid native trajectory in {log.name}")
    if data["total_order_finished"]:
        reason = "order_delivered"
    elif len(ticks) == 120:
        reason = "horizon"
    elif cutoff in ("time_limit", "collected"):
        reason = cutoff
    else:
        raise ValueError(f"Incomplete native trajectory in {log.name}")
    return {"steps": len(ticks), "reason": reason,
            "native_episode_completed": int(reason in ("order_delivered", "horizon"))}


def evaluate(order, directory, output, plate_steps=()):
    from eval_utils import Evaluation, ExpLog

    episodes = ExpLog(str(directory))
    if len(episodes) != 1:
        raise ValueError("Expected one truncated kitchen episode")
    # This is a fresh in-memory copy *after* native truncation. Never add
    # actions that the native deadline removed or change the sealed log.
    for action in episodes.log_data[0]["total_action_list"][0]:
        if action["timestamp"] in plate_steps and action["action"] == "put_obj_in_utensil(oven0)":
            action["action"] = "fill_dish_with_food(oven0)"
    output.mkdir(exist_ok=True, parents=True)
    Evaluation(order_name_list=[order], exp_log=episodes).evaluate(str(output))


def read_evaluation(order, output):
    result = json.loads((output / "evaluation_result.json").read_bytes())[order]
    tes = result["average"]["similarity_and_redundancy"]
    return {"SR": float(result["task_metrics"]["success_rate"]),
            "PC": float((tes["agent_0"]["mean_f1"] + tes["agent_1"]["mean_f1"]) / 2),
            "IC": float(result["statistic"]["initiate_collaboration"]),
            "RC": float(result["statistic"]["respond_collaboration"])}


def grade(order, log, plate_steps, output):
    # This directory label is hardcoded by upstream time_step.py.
    label = Path("deepseek-ai/DeepSeek-V3")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        input_dir = root / "src/data" / label / order
        input_dir.mkdir(parents=True)
        shutil.copyfile(log, input_dir / log.name)
        subprocess.run([sys.executable, str(Path("time_step.py").resolve())], cwd=root, check=True)
        truncated = root / "src/data/truncate_1_5" / label / order
        evaluate(order, truncated, output)
        if plate_steps:
            evaluate(order, truncated, output / "adjusted", plate_steps)
    return report_scores(order, output, plate_steps)


def report_scores(order, output, plate_steps):
    """Use the upstream reports as the source for both verification and aggregation."""
    scores = read_evaluation(order, output)
    scores["native_PC"] = scores["PC"]
    if plate_steps:
        adjusted = read_evaluation(order, output / "adjusted")
        if adjusted["SR"] != scores["SR"]:
            raise ValueError("Plating correction changed native success")
        scores["PC"] = adjusted["PC"]
    return scores
