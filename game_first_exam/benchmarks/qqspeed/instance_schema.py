"""Frozen standard-family submission profile."""

SCHEMA_VERSION = "1.0.0"
BENCHMARK = "qqspeed"
FIELDS = {
    "engine_commit",
    "engine_versions",
    "program_protocol",
    "development_s",
    "html_sha256",
    "render_backend",
}
METRICS = {"race_score"}
PROFILES = {"native-race-hud-gpu-v2"}
REDUCERS = {("family_macro", "1.0.0")}
HTML = "8765c7eee4cd33e00fa4265d22b1e961852189dffdf27ecb42f76148a3934eff"
TRACKS = {
    "city": (HTML, "b54e0efebddb4fce4e4fa7b70cedf41ffae5495d42ad910578ad6e8645ba5cca"),
    "egypt": (HTML, "23e8e1612979a19304e8e016b8f3aac29211bfd22cfeb1a11335de3f6906fc93"),
}
SIM_FILES = "bridge.js practice.py program.py race.py replay.py player.js sandbox.py metric_rules.py".split()
PROGRAM = "qqspeed-program/1.0"


def frozen(family):
    track, initial = TRACKS[family]
    return dict(
        schema_version="game-instance/2.2",
        protocol="game-standard/2.2",
        adapter_version="1.0.0",
        benchmark=BENCHMARK,
        env_id="qqspeed-" + family,
        family=family,
        seed=2026,
        max_steps=18181,
        observation_profile=next(iter(PROFILES)),
        program_protocol=PROGRAM,
        development_s=1800,
        render_backend="nvidia-vulkan-v1",
        engine_commit="54adc1fb64155f9dd7c1c90ecae7b8185ac540b8",
        html_sha256=track,
        engine_versions={
            "playwright": "1.66.0",
            "quickjs": "1.19.4",
            "pillow": "11.3.0",
        },
        capabilities=dict(
            images=True,
            action_mode="text",
            timing="action-stepped",
            native_truncation=False,
        ),
        initial_state_sha256=initial,
        metric_spec=dict(
            primary="race_score",
            reducer="family_macro",
            reducer_version="1.0.0",
            success_label="finished",
        ),
    )


def validate(value):
    import json

    if value["family"] not in TRACKS or json.dumps(value, sort_keys=True) != json.dumps(
        frozen(value["family"]), sort_keys=True
    ):
        raise ValueError("unsupported QQSpeed race specification")
