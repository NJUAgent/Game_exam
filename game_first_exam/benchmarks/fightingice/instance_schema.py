"""Frozen Arena authoring contract, independent of native engine imports."""
import json

SCHEMA_VERSION = "1.0.0"
BENCHMARK = "fightingice"
PROTOCOL = "fightingice-arena-v2"
TASK = "fightingice-garnet-i01-standard"
FIELDS = {"seconds", "release_sha256", "runtime_sha256"}
METRICS = {"submission_accepted"}
PROFILES = {"delayed-garnet-keys-v1"}
REDUCERS = {("family_macro", "1.0.0")}
RELEASES = {
    "DareFightingICE-7.1.zip": "510752a69a097b767677d3911b1407d6a08a721dad4faf2cb5b7a19b988f1c62",
    "resource-7.1.zip": "386fd713f901db00583054528ccfbce315953c157dc16231c4367416d86dce53",
}


def instance(seconds, runtime):
    return dict(benchmark=BENCHMARK, family="garnet", seed=0, protocol=PROTOCOL,
                env_id="DareFightingICE-7.1-GARNET", observation_profile="delayed-garnet-keys-v1",
                capabilities=dict(images=False, timing="native-wall-clock", action_mode="controller"),
                metric_spec=dict(primary="submission_accepted", reducer="family_macro",
                                 reducer_version="1.0.0", success_label="verified_submission"),
                seconds=seconds, release_sha256=RELEASES, runtime_sha256=runtime)


def validate(value):
    import re
    seconds, runtime = value.get("seconds"), value.get("runtime_sha256")
    if (type(seconds) is not int or not 1 <= seconds <= 14400 or not isinstance(runtime, str)
            or not re.fullmatch("[a-f0-9]{64}", runtime)
            or json.dumps(value, sort_keys=True) != json.dumps(instance(seconds, runtime), sort_keys=True)):
        raise ValueError("invalid FightingICE Arena instance")
    return value
