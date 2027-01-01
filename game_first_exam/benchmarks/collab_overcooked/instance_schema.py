"""Freeze one independent two-seat episode and its inclusive delivery deadline."""
from config_schema import mapping

BENCHMARK = "collab_overcooked"
SCHEMA_VERSION = "1.0.0"
NATIVE_PROTOCOL = "collab-overcooked/native"
SOURCE_COMMIT = "d7ae1aa5e63d8ec076e96ee437fcbbd095278ef4"
FIELDS = {"native"}
METRICS = {"exam_score"}
PROFILES = {"native-role-dialogue"}
REDUCERS = {("family_macro", "1.0.0")}


CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}
METRIC = {"primary": "exam_score", "reducer": "family_macro", "reducer_version": "1.0.0",
          "success_label": "order_delivered_on_time"}
ORDERS = {
    "mashed_broccoli_and_bean_patty": "level_5",
    "mashed_carrot_and_chickpea_patty": "level_5",
    "mashed_cauliflower_and_lentil_patty": "level_5",
    "mashed_potato_and_pea_patty": "level_5",
    "mashed_sweet_potato_and_bean_patty": "level_5",
    "potato_carrot_and_onion_patty": "level_6",
    "romaine_lettuce_pea_and_tomato_patty": "level_6",
    "sweet_potato_spinach_and_mushroom_patty": "level_6",
    "taro_bean_and_bell_pepper_patty": "level_6",
    "zucchini_green_pea_and_onion_patty": "level_6",
}


# The pinned time_step.py uses t <= floor(1.5 * reference), starting at t=0.
REFERENCE_STEPS = {"level_5": 55, "level_6": 64}


def deadline(order):
    return 1 + 3 * REFERENCE_STEPS[ORDERS[order]] // 2


def opening(cfg):
    import hashlib
    import json
    return hashlib.sha256(json.dumps(cfg, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def validate(instance):
    value = instance["native"]
    mapping(value, {"benchmark", "protocol", "family", "seed", "order", "source_commit",
                    "layout", "horizon", "repeats", "policy", "delivery_step"}, label="Collab-Overcooked instance")
    if (value["benchmark"], value["protocol"], value["source_commit"], value["layout"],
            value["horizon"], value["seed"]) != (
                BENCHMARK, NATIVE_PROTOCOL, SOURCE_COMMIT, "new_env", 120, 0):
        raise ValueError("unknown Collab-Overcooked integration profile")
    if (value["policy"] != "codex-pair" or value["repeats"] != 1 or instance["seed"] != 0
            or instance["family"] != value["family"] or instance["env_id"] != value["order"]
            or ORDERS.get(value["order"]) != value["family"] or instance["max_steps"] != 120
            or type(value["delivery_step"]) is not int or value["delivery_step"] != deadline(value["order"])
            or instance["initial_state_sha256"] != opening(value)
            or instance["metric_spec"] != METRIC or instance["capabilities"] != CAPABILITIES):
        raise ValueError("Unexpected native two-seat kitchen")
