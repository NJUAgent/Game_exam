BENCHMARK = "lunarlander"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"landing_score"}
REDUCERS = {("family_macro", "1.0.0")}
# Seed, decisions, gravity, wind, turbulence, opening actions, minimum return,
# maximum offset, speed, tilt and fuel. None disables a check.
FLIGHTS = {
    "calm": (4, 1000, -10, 0, 0, '', 200, None, None, None, None),
    "glide": (12, 660, -9, 0, 0, '00000000', 220, 0.18, None, None, None),
    "descent": (6, 630, -10, 0, 0, '00000000000000000', 235, 0.15, None, None, None),
    "drift": (42, 600, -10, 0, 0, '0000000000000000000000000', 240, 0.12, None, None, None),
    "starboard": (9, 370, -10, 0, 0, '1110000000000000000', 305, 0.05, 0.16, 0.13, None),
    "port": (5, 220, -10, 0, 0, '333300000000000000', 250, 0.012, 0.18, 0.03, 780),
    "pitch": (15, 220, -9.5, 0, 0, '11111000000000000000000', 270, 0.035, 0.16, 0.07, 700),
    "dive": (23, 350, -10, 0, 0, '333330000000000000000000000000', 285, 0.025, 0.14, 0.13, None),
    "breeze": (17, 435, -8, 6, 0.5, '', 285, 0.02, 0.17, 0.24, None),
    "gusts": (4, 390, -10, 15, 1.5, '', 240, 0.06, 0.32, 0.23, None),
    "heavy": (28, 320, -11.5, 10, 1, '', 270, 0.06, 0.25, 0.12, None),
    "turbulence": (31, 420, -9, 18, 2, '0000000000', 250, 0.1, 0.25, 0.16, None),
    "reserve": (19, 260, -10, 0, 0, '', 235, 0.03, 0.15, 0.08, 980),
    "centerline": (35, 345, -9, 10, 1, '', 275, 0.065, 0.2, 0.1, 1360),
    "soft": (45, 380, -10, 11, 1, '00000000', 260, 0.065, 0.15, 0.25, 1020),
    "precision": (8, 360, -10, 15, 1.5, '', 280, 0.075, None, None, 630),
    "approach": (46, 340, -11, 13, 1.4, '333000000', 285, 0.055, 0.18, 0.18, 1480),
    "crosswind": (21, 315, -9.5, 17, 1.7, '11100000000', 290, 0.05, 0.22, 0.32, 1230),
    "squall": (8, 295, -11.3, 18, 1.9, '333300000000', 290, 0.045, 0.45, 0.12, 760),
    "finale": (15, 270, -10, 20, 2, '1111000000000000', 255, 0.08, 0.18, 0.16, 925),
}


def landing_score(family, terminated, metrics):
    if not terminated or metrics["last_reward"] != 100:
        return 0.0
    target, *limits = FLIGHTS[family][6:]
    values = (abs(metrics["offset"]), metrics["approach_speed"], metrics["approach_tilt"], metrics["fuel_used"])
    checks = [metrics["score"] >= target]
    checks.extend(v is not None and v <= limit for v, limit in zip(values, limits) if limit is not None)
    # One point for landing, one point for each applicable test.
    return (1 + sum(checks)) / (1 + len(checks))


def validate(value):
    family = value["family"]
    if family not in FLIGHTS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != FLIGHTS[family][:2]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "enum", "timing": "action-stepped",
                                  "native_truncation": True}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "landing_score", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
