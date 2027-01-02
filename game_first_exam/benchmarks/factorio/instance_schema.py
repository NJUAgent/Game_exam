"""Static contract for the pinned FLE Lab-play tasks."""
from config_schema import mapping

BENCHMARK = "factorio"
SCHEMA_VERSION = "1.0.0"
NATIVE_PROTOCOL = "fle/lab-play-text"
SOURCE_COMMIT = "6439e18b7870770454cf91eb36b3d1e6412724f4"
# Keyed by the actual FLE task. Item names are Factorio IDs, not task-name stems.
PROFILES_BY_TASK = {
    "steel_plate_throughput": ("easy", "steel-plate", ("iron-plate",)),
    "engine_unit_throughput": ("medium", "engine-unit", ("steel-plate", "iron-gear-wheel", "pipe")),
    "logistics_science_pack_throughput": ("medium", "logistic-science-pack", ("transport-belt", "inserter")),
    "piercing_round_throughput": ("hard", "piercing-rounds-magazine",
                                  ("firearm-magazine", "steel-plate", "copper-plate")),
    "military_science_pack_throughput": ("hard", "military-science-pack",
                                         ("piercing-rounds-magazine", "grenade", "stone-wall")),
}
TASKS = frozenset(PROFILES_BY_TASK)
FIELDS = {"native"}
METRICS = {"exam_score"}
PROFILES = {"lab-play-text"}
REDUCERS = {("family_macro", "1.0.0")}
CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": True}
METRIC = {"primary": "exam_score", "reducer": "family_macro", "reducer_version": "1.0.0",
          "success_label": "sustained_automation"}
RESEARCH = "1bb767887d2268a09bfbaf95e3466218ddfb78c8020ac4d8dc20c2c1f37f5611"
OPENING = "648e6e74b6644b56fd4bba563e478389e672ea1f88c0feb591674620fb756f3b"


def validate(instance):
    value = instance["native"]
    if (instance["family"] != "lab-play" or instance["env_id"] != value["task_key"]
            or instance["seed"] != 0 or instance["max_steps"] != 64 or instance["initial_state_sha256"] != OPENING
            or value["research_sha256"] != RESEARCH or value["factory_test"] != "dual-5-3-5/1"
            or value["initial_state_sha256"] != OPENING or instance["capabilities"] != CAPABILITIES
            or instance["metric_spec"] != METRIC):
        raise ValueError("Unexpected FLE exam profile")
    mapping(value, {"benchmark", "protocol", "family", "seed", "task_key", "scenario",
                    "source_commit", "action_limit", "target_per_minute", "research_sha256", "factory_test", "initial_state_sha256"}, label="FLE instance")
    if (value["benchmark"], value["protocol"], value["family"], value["source_commit"]) != (
            BENCHMARK, NATIVE_PROTOCOL, "lab-play", SOURCE_COMMIT):
        raise ValueError("unknown FLE integration profile or source")
    if value["task_key"] not in TASKS or value["scenario"] != "default_lab_scenario":
        raise ValueError("unsupported FLE task or scenario")
    if (any(type(value[k]) is not int for k in ("action_limit", "target_per_minute", "seed"))
            or (value["action_limit"], value["target_per_minute"], value["seed"]) != (64, 16, 0)):
        raise ValueError("FLE action limit, quota and upstream seed policy must match")
