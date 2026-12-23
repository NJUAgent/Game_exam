"""Validate the final native GPI response against the shot ledger."""
from config_schema import mapping


def validate_metrics(final, instance):
    m = final["metrics"]
    mapping(m, {"native_level_score", "native_state", "shots"})
    score, state = m["native_level_score"], m["native_state"]
    if (type(score) is not int or score < 0 or score != final["return"]
            or type(m["shots"]) is not int or m["shots"] != final["steps"]
            or state not in ("PLAYING", "WON", "LOST")
            or final["terminated"] != (state != "PLAYING") or final["success"] != (state == "WON")):
        raise ValueError("inconsistent GPI score or level outcome")
