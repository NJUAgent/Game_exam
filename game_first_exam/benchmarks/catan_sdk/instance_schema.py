"""Trusted settings for the frozen Catan program exam."""

BENCHMARK = "catan_sdk"
SCHEMA_VERSION = "1.0.0"
NATIVE_PROTOCOL = "catan-sdk/python-player"
SOURCE_COMMIT = "ee0632d7d03847f0f652c5723fba12b03115906e"
FIELDS = {"native"}
METRICS = {"exam_score"}
PROFILES = {"native-player-state"}
REDUCERS = {("family_macro", "1.0.0")}
SOURCE_URL = "https://github.com/SirjanK/catan-sdk.git"
RUNTIME_IMAGE = "game-exam-catan:" + SOURCE_COMMIT


CITYBOT_VERSION = "1.0.0"
CITYBOT_SHA256 = "353ea9efa115d10a068d1120b16d240cbcd81acaa14c4b19fb11a4f4a4601ff3"
WEIGHTS_PCT = {"CCC": 40, "CCD": 20, "CCH": 20, "DDC": 20}
GROUPS = tuple(WEIGHTS_PCT)
# The public instance identifier is independent of all eight private boards.
EDITION_SEED = 30000
SEEDS = (845449129, 556270901, 743161605, 2097377682, 413645621, 2083371949, 913120454, 129653338)
# Two boards per block cover all four seats. Rows index the controller's absolute seat.
PAIRS = ((0, 1), (2, 3), (0, 2), (1, 3), (0, 3), (1, 2), (0, 2), (1, 3))
SINGLETON = ((1, 2, 3, 0), (2, 3, 0, 1), (3, 0, 1, 2), (1, 3, 0, 2))
PER_GROUP = {g: len(SEEDS) * (4 if g == "CCC" else 2) for g in GROUPS}
MATCHES = sum(PER_GROUP.values())
MAX_TURNS = 500
TARGET = 10
SETUP = 2
NATIVE = {
    "benchmark": BENCHMARK, "family": "program", "protocol": NATIVE_PROTOCOL,
    "source_commit": SOURCE_COMMIT, "seed": EDITION_SEED, "groups": list(GROUPS),
    "citybot_version": CITYBOT_VERSION, "citybot_sha256": CITYBOT_SHA256,
    "weights_pct": dict(WEIGHTS_PCT),
    "seeds": list(SEEDS), "seat_pairs": list(map(list, PAIRS)),
    "singleton_seats": list(map(list, SINGLETON)), "max_turns": MAX_TURNS, "target_vp": TARGET,
}


def schedule(cfg):
    """Yield the group, seed, controller seat and actual clockwise player order."""
    for group in cfg["groups"]:
        for i, seed in enumerate(cfg["seeds"]):
            seats = range(4) if group == "CCC" else cfg["seat_pairs"][i]
            for seat in seats:
                majority = group[1]  # the repeated opponent is always in the middle
                order = [majority] * 4
                order[seat] = "X"
                if group[0] != group[-1]:
                    alone = cfg["singleton_seats"][i // 2][seat]
                    order[alone] = group[-1] if group[0] == majority else group[0]
                yield group, seed, seat, "".join(order)


def validate_exam(value):
    if schedule_hash(value) != schedule_hash(NATIVE):
        raise ValueError("Unexpected program exam configuration")


CAPABILITIES = {"images": False, "action_mode": "enum", "timing": "action-stepped", "native_truncation": False}
METRIC = {"primary": "exam_score", "reducer": "family_macro", "reducer_version": "1.0.0",
          "success_label": "won_all_matches"}


def schedule_hash(cfg):
    import hashlib
    import json
    return hashlib.sha256(json.dumps(cfg, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()).hexdigest()


def validate(value):
    if not isinstance(value, dict) or value.get("protocol") != "game-standard/2.2":
        raise ValueError("Expected a standard Catan program exam")
    cfg = value.get("native")
    validate_exam(cfg)
    if (value["seed"] != cfg["seed"] or value["family"] != cfg["family"]
            or value["env_id"] != NATIVE_PROTOCOL or value["max_steps"] != MATCHES
            or value["metric_spec"] != METRIC or value["capabilities"] != CAPABILITIES
            or value["initial_state_sha256"] != schedule_hash(cfg)):
        raise ValueError("Unexpected frozen controller exam")
