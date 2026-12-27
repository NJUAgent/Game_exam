BENCHMARK = "flatland"
SCHEMA_VERSION = "1.0.0"
FIELDS = set()
PROFILES = {"native-state-v1"}
METRICS = {"win"}
REDUCERS = {("family_macro", "1.0.0")}
SCENARIOS = {'commuter': (8, 56),
 'express': (16, 117),
 'junction': (33, 120),
 'rushhour': (29, 103),
 'terminal': (39, 149),
 'platforms': (52, 257),
 'maintenance': (65, 151),
 'connections': (77, 185),
 'freight': (91, 131),
 'nightshift': (117, 134),
 'interchange': (165, 159),
 'platform-order': (189, 172),
 'counterflow': (202, 175),
 'arrival-pulse': (188, 134),
 'recovery': (332, 115),
 'possession': (356, 115),
 'headway': (385, 147),
 'cascade': (425, 131),
 'peak': (433, 162),
 'resilience': (643, 148)}


def validate(value):
    family = value["family"]
    if family not in SCENARIOS or value["env_id"] != BENCHMARK + "-" + family:
        raise ValueError("Unknown scenario")
    if (value["seed"], value["max_steps"]) != SCENARIOS[family]:
        raise ValueError("Scenario seed or budget changed")
    if value["capabilities"] != {"images": False, "action_mode": "text", "timing": "action-stepped",
                                  "native_truncation": False}:
        raise ValueError("Unexpected capabilities")
    if value["metric_spec"] != {"primary": "win", "reducer": "family_macro",
                                "reducer_version": "1.0.0", "success_label": "task_solved"}:
        raise ValueError("Unexpected scoring rules")
