"""Frozen standard-family submission profile."""

SCHEMA_VERSION = "1.0.0"
BENCHMARK = "driftline"
FIELDS = {
    "engine_commit",
    "engine_versions",
    "program_protocol",
    "development_s",
    "track_sha256",
}
METRICS = {"progress"}
PROFILES = {"native-webgl2-hud-960x540-v1"}
REDUCERS = {("family_macro", "1.0.0")}
TRACKS = {
    "crossover": (
        "2c03a0736488004657a20e91c290979c5ef925cbb3bbfa97acb00fb01d465e8a",
        "d94c25eca5287faa5c146ac1f57149f06cea19d9711d797cbc1f9fa22e6c1a2a",
    ),
    "showcase": (
        "3083b1fdd27297b5ef0bb1faa33f55bb7d2a2a0132349b9cc563105ec30cc571",
        "bd10c7df786106a923184525a5974f1ff9449960ccd0f0306c9acf323fcff874",
    ),
}
PROGRAM = "driftline-program/1.1"
PROGRAM_SIM_FILES = (
    "engine.mjs",
    "native_screen.py",
    "screen.zip",
    "LICENSE",
    "metric_rules.py",
    "player.html",
    "practice.py",
    "program.py",
    "progress.py",
    "race.py",
    "replay.py",
    "resolve.mjs",
    "sandbox.py",
    "scene.js",
    "vision.py",
)
PROGRAM_SIM_DIRS = ("native",)


def frozen(family):
    track, initial = TRACKS[family]
    return {
        "schema_version": "game-instance/2.2",
        "protocol": "game-standard/2.2",
        "adapter_version": "1.0.0",
        "benchmark": BENCHMARK,
        "env_id": "driftline-" + family,
        "family": family,
        "seed": 0,
        "max_steps": 18000,
        "observation_profile": next(iter(PROFILES)),
        "program_protocol": PROGRAM,
        "development_s": 1800,
        "engine_commit": "efeedc54cfc58c968c4d9ada6fef8aacdbcb690f",
        "track_sha256": track,
        "engine_versions": {
            "node": "22.23.4",
            "quickjs": "1.19.4",
            "pillow": "11.3.0",
            "playwright": "1.66.0",
            "chromium": "160.0.8195.19",
            "three": "0.186.1",
        },
        "capabilities": {
            "images": True,
            "action_mode": "text",
            "timing": "action-stepped",
            "native_truncation": False,
        },
        "initial_state_sha256": initial,
        "metric_spec": {
            "primary": "progress",
            "reducer": "family_macro",
            "reducer_version": "1.0.0",
            "success_label": "finished",
        },
    }


def validate(value):
    import json

    if value["family"] not in TRACKS or json.dumps(value, sort_keys=True) != json.dumps(
        frozen(value["family"]), sort_keys=True
    ):
        raise ValueError("unsupported Driftline race specification")
