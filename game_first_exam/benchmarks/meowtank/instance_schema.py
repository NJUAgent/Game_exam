"""Frozen development conditions. Private pairings never enter the task."""
BENCHMARK = "meowtank"
SCHEMA_VERSION = "1.0.0"
PROTOCOL = "game-submission/1.0"
ENGINE = "90d26ce8e710f27e0d7b200172630c8a41722c7b"
FIELDS = set()
PROFILES = {"tank-public-state-v1"}
METRICS = {"buildable"}
REDUCERS = {("family_macro", "1.0.0")}
NATIVE_BINDINGS = {
    "/workspace/" + name: "game_first_exam/benchmarks/meowtank/kit/vendor/" + name
    for name in ("tank.hpp", "tank_main.cpp", "core.py", "engine.py", "judge/referee.cpp", "judge/cycles.hpp")
}


def validate(instance):
    if (instance["engine_commit"] != ENGINE or instance["env_id"] != "tank-cpp-0.1"
            or instance["family"] != "bot-development" or instance["seed"] != 8
            or instance["submission_files"] != ["bot.cpp"]
            or instance["metric_spec"]["success_label"] != "buildable"):
        raise ValueError("unknown Tank Battle submission conditions")
