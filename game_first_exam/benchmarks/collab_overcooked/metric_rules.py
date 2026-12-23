"""Separate the kitchen's delivery event from on-time success in this exam."""
import math


def validate_metrics(final, instance):
    metrics = final["metrics"]
    if (set(metrics) - {"exam_score"} != {"kitchen_steps", "delivered", "oven_plate_steps"}
            or type(final["steps"]) is not int or not 1 <= final["steps"] <= instance["max_steps"]
            or type(metrics["kitchen_steps"]) is not int or metrics["kitchen_steps"] != final["steps"]
            or type(metrics["delivered"]) is not int or metrics["delivered"] != int(final["success"])
            or final["success"] != final["terminated"] or final["success"] != (final["return"] > 0)):
        raise ValueError("Inconsistent joint trajectory")
    plates = metrics["oven_plate_steps"]
    if (not isinstance(plates, list) or any(type(t) is not int or not 1 <= t <= final["steps"] for t in plates)
            or plates != sorted(set(plates)) or (plates and instance["family"] not in ("level_5", "level_6"))):
        raise ValueError("Invalid oven plating evidence")


def exam_rewards(status, native, corrections):
    keys = ("SR", "PC", "native_PC", "IC", "RC")
    scores = {key: native[key] for key in keys}
    if any(type(x) not in (int, float) or not math.isfinite(x) or not 0 <= x <= 1 for x in scores.values()):
        raise ValueError("Invalid native metric")
    sr = scores["SR"]
    if sr != status["on_time"] or (not corrections and scores["PC"] != scores["native_PC"]):
        raise ValueError("Native score disagrees with the sealed episode")
    return {**scores, "delivered": status["delivered"], "on_time": status["on_time"],
            "late": status["delivered"] - status["on_time"],
            "oven_corrections": len(corrections),
            "exam_score": 70 * sr + 30 * scores["PC"],
            "native_exam_score": 70 * sr + 30 * scores["native_PC"],
            "success": float(sr), "result_valid": 1, "steps": status["steps"],
            "native_episode_completed": status["native_episode_completed"],
            "control_cutoff": 1 - status["native_episode_completed"],
            "control_timed_out": int(status["reason"] == "time_limit")}
