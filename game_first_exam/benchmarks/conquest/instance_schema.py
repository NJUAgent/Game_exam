BENCHMARK = "conquest"
SCHEMA_VERSION = "1.0.0"
PROGRAM = "conquest-bot/2.0"
FIELDS = {"program_protocol", "development_s", "official_seeds", "entrants"}
METRICS = {"submission_present"}
REDUCERS = {("family_macro", "1.0.0")}
PROFILES = {"full-map-v1"}
SEEDS = [13612445, 477738618, 112078043, 700813261, 109911092]
EVENTS = {"smoke": SEEDS[:1], "championship": SEEDS}


def validate(instance):
    family = instance["family"]
    if (family not in EVENTS or EVENTS[family] != instance["official_seeds"]
            or any(type(i) is not int for i in instance["official_seeds"])
            or instance["capabilities"] != {"images": False, "action_mode": "text",
                                           "timing": "action-stepped", "native_truncation": True}
            or instance["program_protocol"] != PROGRAM or instance["development_s"] != 1800
            or type(instance["development_s"]) is not int or type(instance["entrants"]) is not int
            or instance["entrants"] != 2 or instance["seed"] != 426587 or instance["max_steps"] is not None
            or instance["env_id"] != "conquest-" + family + "-v2"
            or instance["metric_spec"]["primary"] != "submission_present"
            or instance["metric_spec"]["success_label"] != "bot_frozen"):
        raise ValueError("unsupported Conquest event")
