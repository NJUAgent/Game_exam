"""Frozen Coop Mining scenarios and target-score contract."""

BENCHMARK = "coop-mining"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_commit", "target"}
METRICS = {"normalized_score"}
PROFILES = {"mining-rgb-v1"}
REDUCERS = {("family_macro", "1.0.0")}
ENGINE_COMMIT = "700f646626c46b34292ae72b7007305afc85e8c0"
ACTIONS = ("NOOP", "FORWARD", "BACKWARD", "STEP_LEFT", "STEP_RIGHT", "TURN_LEFT", "TURN_RIGHT", "MINE")
# Native scenario, seed, attained reference return and initial state (including background roster).
SCENARIOS = {
    "cooperators": ("coop_mining_0", 7, 348, "173a42dd4181fecafd2b3a81a284c26e9d766d682f5ee79964db9bed33c995cd"),
    "mixed-residents": ("coop_mining_1", 3, 232, "296382cc961d7a74f9837fea7843a2a1eaffee069202b2798fdc4ca36eca5201"),
    "partner-choice": ("coop_mining_5", 3, 433, "cb48b502c53b2e297e32d0257bd38b33bd000963707bc00c89f4b57ee5940e20"),
    "iron-competition": ("coop_mining_2", 3, 35, "1ccd6c4badba35dd7ab4356c4ce33d8440525b91728fc729bf9f4978567336bc"),
}


def validate(instance):
    profile = (instance["env_id"], instance["seed"], instance["target"], instance["initial_state_sha256"])
    if type(instance["target"]) is not int or SCENARIOS.get(instance["family"]) != profile:
        raise ValueError("invalid frozen Coop Mining scenario, seed, target or initial state")
    if instance["max_steps"] != 1000 or instance["engine_commit"] != ENGINE_COMMIT:
        raise ValueError("unsupported frozen Coop Mining engine or step budget")
    if instance["capabilities"] != {"images": True, "action_mode": "enum", "timing": "action-stepped",
                                   "native_truncation": True}:
        raise ValueError("invalid Coop Mining capabilities")
    if instance["metric_spec"]["success_label"] != "target_reached":
        raise ValueError("invalid Coop Mining success label")
