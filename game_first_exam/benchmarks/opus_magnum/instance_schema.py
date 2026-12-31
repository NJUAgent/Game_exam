"""Trusted configuration for a single omsim puzzle."""

BENCHMARK = "opus_magnum"
SCHEMA_VERSION = "1.0.0"
NATIVE_PROTOCOL = "omsim/solution-file"
SOURCE_COMMIT = "7f2f44786915b75381c6ddb5e2b75c8775cb678e"
FIELDS = {"native"}
METRICS = {"solved", "completion_score", "cost", "cycles", "area", "instructions"}
PROFILES = {"native-puzzle-file"}
REDUCERS = {("family_macro", "1.0.0")}


CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}


# Puzzle SHA-256, number of reagent ports, number of product ports.
EXAM_PUZZLES = {
    "Elbow": ("3f5707c62ab64f01c32e5ec332e06a80c67570da7761f07dc715b14f9f5309ff", 2, 1),
    "Conversion": ("5fbc68a339d40e06ada8d51e868a5f3b1cdd8e0283fccae72da8a60b08b114ba", 2, 2),
    "Triage": ("21acbfab3f7a404acc6c728c80a8b6795db4412bccfb5aa6a90de76f6d5cb1a8", 2, 3),
    "Weave": ("d25af9021a26816c749937ec147bd1506126264b6868e109981fde8e6807b4c5", 3, 3),
}


def validate(value):
    if not isinstance(value, dict) or value.get("protocol") != "game-standard/2.2":
        raise ValueError("expected a standard Opus Magnum instance")
    native = value["native"]
    puzzle = value["env_id"]
    if puzzle not in EXAM_PUZZLES:
        raise ValueError("unknown omsim puzzle")
    digest, _, outputs = EXAM_PUZZLES[puzzle]
    if native != {"benchmark": BENCHMARK, "protocol": NATIVE_PROTOCOL,
                  "source_commit": SOURCE_COMMIT, "puzzle_sha256": digest}:
        raise ValueError("wrong exam puzzle digest or omsim configuration")
    expected = "multi-output" if outputs > 1 else "construction"
    if (value["family"] != expected or value["capabilities"] != CAPABILITIES
            or value["observation_profile"] != "native-puzzle-file" or value["max_steps"] != 12
            or value["metric_spec"]["primary"] != "completion_score"
            or value["metric_spec"]["success_label"] != "valid_solution"
            or value["seed"] != 0):
        raise ValueError("inconsistent opus_magnum exam configuration")
