"""Frozen native assignments and Game Exam's acceptance thresholds."""
from config_schema import validate_engine_versions

BENCHMARK = "holding-pattern"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"assignment", "engine_versions", "penalty_limit"}
METRICS = {"dispatch_score"}
PROFILES = {"tower-program-v1"}
REDUCERS = {("family_macro", "1.0.0")}
REVISION = "f4d864ebfb7a9c9d701466ebdc889a9ebe5f59ad"
VERSIONS = {"holding_pattern": f"0.0.0-git.{REVISION}", "node": "22.23.2", "quickjs_emscripten": "0.32.0"}
CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": True}
# Assignment, native seed, arrivals, departures, native last scheduled second.
ASSIGNMENTS = {
    "mixed-traffic": ("a2", 2, 5, 8, 790),
    "the-merge": ("a3", 3, 9, 5, 700),
    "rush-hour": ("a4", 2771503051, 12, 10, 1206),
}


PENALTY_LIMITS = {"the-merge": 440, "mixed-traffic": 1400, "rush-hour": 750}


def validate(value):
    validate_engine_versions(value["engine_versions"], VERSIONS)
    assignment, seed, *_ = ASSIGNMENTS.get(value["family"], (None, None))
    # The common protocol reserves the high bit; the engine still receives the full upstream seed.
    if (assignment is None or value["assignment"] != assignment or value["seed"] != (seed & 0x7fff_ffff)
            or value["env_id"] != f"HoldingPattern-{assignment}-{REVISION[:12]}"):
        raise ValueError("unknown family or wrong native assignment/seed")
    if value["max_steps"] != 1 or value["capabilities"] != CAPABILITIES:
        raise ValueError("Holding Pattern requires one sealed submission")
    if type(value["penalty_limit"]) is not int or value["penalty_limit"] != PENALTY_LIMITS[value["family"]]:
        raise ValueError("invalid native penalty target")
    if value["metric_spec"]["success_label"] != "penalty_target_met":
        raise ValueError("invalid Holding Pattern success label")


def target_met(status, result, limit):
    return (status == "native_result" and result["collisions"] == result["unfinished"] == result["errors"] == 0
            and result["score"] <= limit)


def dispatch_score(status, result, limit):
    if status != "native_result" or result["errors"]:
        return 0
    completion = result["handled"] / result["flights"]
    # Native return retains the fixed 2000/1000 penalties. In the normalized
    # score, account for each unfinished flight and collision only once.
    efficiency = limit / max(limit, result["delayPts"] + result["fuelPts"])
    safety = result["flights"] / (result["flights"] + 2 * result["collisions"])
    return 100 * completion * efficiency * safety
