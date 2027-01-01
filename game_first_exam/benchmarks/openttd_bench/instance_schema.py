"""Trusted selector for a pinned upstream OpenTTD-Bench scenario."""
import re

BENCHMARK = "openttd_bench"
SCHEMA_VERSION = "1.0.0"
NATIVE_PROTOCOL = "openttd-bench/company-api"
SOURCE_COMMIT = "866ac7696a138ee242891e9659b4bb49318902a2"
FIELDS = {"native"}
METRICS = {"exam_score"}
PROFILES = {"native-company-api"}
REDUCERS = {("family_macro", "1.0.0")}


def validate(value):
    if isinstance(value, dict) and "native" in value:
        return validate_standard(value)
    if isinstance(value, dict) and "family" in value and value.get("protocol") == NATIVE_PROTOCOL:
        return validate_exam(value)

    fields = {"benchmark", "protocol", "source_commit", "scenario", "seed"}
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError("unexpected OpenTTD-Bench environment fields")
    if (value["benchmark"], value["protocol"], value["source_commit"]) != (BENCHMARK, NATIVE_PROTOCOL, SOURCE_COMMIT):
        raise ValueError("unknown OpenTTD-Bench environment profile")
    if not isinstance(value["scenario"], str) or not re.fullmatch(r"[a-z][a-z0-9_]*", value["scenario"]):
        raise ValueError("scenario must name a module in the upstream scenario directory")
    if type(value["seed"]) is not int or not 0 <= value["seed"] <= 4294967295:
        raise ValueError("seed must be a 32-bit unsigned integer")


RUNTIME_IMAGE = "game-exam-openttd:" + SOURCE_COMMIT


def validate_exam(value):
    fields = {"benchmark", "family", "protocol", "source_commit", "seed", "slot", "town_sha256"}
    if not isinstance(value, dict) or set(value) != fields:
        raise ValueError("Invalid rail configuration")
    group, slot = value["family"], value["slot"]
    if ((value["benchmark"], value["protocol"], value["source_commit"]) != (BENCHMARK, NATIVE_PROTOCOL, SOURCE_COMMIT)
            or not isinstance(group, str) or group not in OPENINGS or type(slot) is not int
            or not 1 <= slot <= len(OPENINGS[group]) or type(value["seed"]) is not int):
        raise ValueError("Invalid OpenTTD rail scenario")
    seed, signature = OPENINGS[group][slot - 1]
    if value["seed"] != seed or value["town_sha256"] != (None if group == "O1" else signature):
        raise ValueError("Rail scenario differs from the frozen map")
    return seed, signature


CAPABILITIES = {"images": False, "action_mode": "enum", "timing": "action-stepped", "native_truncation": False}
METRIC_SPEC = {"primary": "exam_score", "success_label": "full_credit",
               "reducer": "family_macro", "reducer_version": "1.0.0"}

# The original two-town signature and the first five qualifying seeds per
# distance quartile, in survey order. The engine rechecks the actual layout.
OPENINGS = {
    "O1": [
        [
            101,
            "2640370559aa5b6dd036f981024de94d3e153f54707f27dcf4908cfef8dd3e1a"
        ],
        [
            101,
            "2640370559aa5b6dd036f981024de94d3e153f54707f27dcf4908cfef8dd3e1a"
        ],
        [
            101,
            "2640370559aa5b6dd036f981024de94d3e153f54707f27dcf4908cfef8dd3e1a"
        ]
    ],
    "O2": [
        [
            2002,
            "4d1ff0e3059c9d0b41c3bcc253f2bcbc87cdc25c1af9c0720c274837fdeef53f"
        ],
        [
            2004,
            "9bb368318dbf6adb0978398769b605ef4cdc994d2be0e6f034907d39a54af436"
        ],
        [
            2007,
            "1e9201a9fd44f657224eb1fdc37d3ec4784fb9ec94caf33426f140e6691c6797"
        ],
        [
            2020,
            "d4cd3b17baaeaecceaada35f7bda98a85b15bc3ac137754569d027d3d022ed01"
        ],
        [
            2022,
            "9a7ef1d41b9540f8d7ec33178ce2e412b8c5cace735ad06a6bda0bada711ce3a"
        ]
    ],
    "O3": [
        [
            2001,
            "1bdfac2660e5409078be67bf2a08f7664de710564cb0f3b03fd5a8e97652273b"
        ],
        [
            2008,
            "9357387351cf473a89a0911969f2cba9147b91da0eb79b87e8364e9e57589f6f"
        ],
        [
            2011,
            "502b58bb2e8430385c7b9833afb1475693be948200303c57a506f08e50fee702"
        ],
        [
            2012,
            "6160891417f0b2936ff0b03812e8a7e41e49e4d3f87cf9fe956feb02ef546914"
        ],
        [
            2015,
            "adf624670d9a2eac921bcc86f9d5ced18a9590c40ba3a2430c45fa5996518520"
        ]
    ]
}


def validate_standard(value):
    native = value["native"]
    seed, signature = validate_exam(native)
    group = native["family"]
    scenario = "two_towns_rail" if group == "O1" else "versus_ai_rail"
    if (value["family"] != group or value["env_id"] != scenario
            or value["seed"] != seed
            or value["initial_state_sha256"] != signature or value["max_steps"] is not None
            or value["metric_spec"] != METRIC_SPEC or value["capabilities"] != CAPABILITIES):
        raise ValueError("OpenTTD task differs from the frozen native scenario")
