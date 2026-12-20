"""Pinned scenarios and per-map normalization scores."""
from config_schema import validate_engine_versions

BENCHMARK = "selenia_city"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"source_commit", "scenario_sha256", "engine_versions"}
METRICS = {"native_score"}
PROFILES = {"native-month-input-v1"}
REDUCERS = {("family_macro", "1.0.0")}
CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}
SOURCE_COMMIT = "d1cc8a14b1f43692f5ce52c17946ef9039d4cb0e"
SCENARIO_SHA256 = "ad7b7eaf3a3a1d87a3caa6f0cc5436f7ac59e68f87183bc31a9ed2422992548e"
ENGINE_VERSIONS = {"codingame-sdk": "4.5.0"}
MONTHS = 20
SUCCESS_LABEL = "native_referee_win"


SCENARIOS = {
    "test1.json": ("transport", "ad7b7eaf3a3a1d87a3caa6f0cc5436f7ac59e68f87183bc31a9ed2422992548e", 53800),
    "test3.json": ("balance", "419f9ffdbe1adcf3bbf25ec77afad5bfdcec6056a879f7272f9e1047dd11b644", 244440),
    "C1-B.json": ("balance", "a0ef5c0c8b5f41a923ffb76358c38b4800a8c5d2e3fbf3e427e583a67cf4e245", 373484),
    "C1-C.json": ("balance", "c5efcc5552ad619fa125cd25872f3bd684c7650c47df9478699434f893e9c62c", 454181),
    "C2-A.json": ("expansion", "afca43e3a141308d1804576a52a7a6ce9dfd434835a3df7987c5ca0cc5cb974c", 487172),
    "C2-B.json": ("expansion", "c3e2bf17d46fdec4d02ef1702fd27d658952b4399a3107dc4df4dc2d5a6c5da7", 551149),
    "C2-C.json": ("expansion", "a87983d1f16cc35771a1bd32ee75fb182b19938f78d4de8602c097d5c8bbcb0a", 495836),
    "C2-D.json": ("expansion", "24134a3e8a23a2e2e95ed9ab54240f19123a8733bef51e3e47b42acabadc7b02", 476544),
    "C2-E.json": ("expansion", "762b108ccf453496bced08f99b47a4e67f3ac66909bc889696926ee7e6f47cd3", 445664),
    "C3-A.json": ("transfer", "fa1a753ee5e0d19dc3bdb00b5b15b1e7be2da43284386b8af06c6d6199ae77d6", 480112),
    "C3-B.json": ("transfer", "f0dee10faa51d5bc2cfc16ca38cb1e8c516b775ca4fef7e0d6fccbe5b072dfd4", 476837),
    "C3-C.json": ("transfer", "bfa320cd89a37555361c0a0b6f15a10ab662bde9d1a5b5697394baee07070374", 418268),
    "C3-D.json": ("transfer", "e3e2d7086580634e43aa0f8af3daf7ac9acc781dfcd80da87e5884e8d52c1c3c", 432702),
    "C3-E.json": ("transfer", "a265de6b12e45b170bf1f22f7422e9a6a1e5c1dae4d5a85b35f02cf8aa20c058", 476566),
}


def validate(value):
    if value["env_id"] not in SCENARIOS or value["seed"] != 0:
        raise ValueError("unknown Selenia City scenario")
    family, digest, _ = SCENARIOS[value["env_id"]]
    if value["family"] != family or (family != "transport" and value["max_steps"] != MONTHS):
        raise ValueError("unexpected Selenia City family or budget")
    if value["source_commit"] != SOURCE_COMMIT or value["scenario_sha256"] != digest:
        raise ValueError("Selenia City map or source mismatch")
    if value["capabilities"] != CAPABILITIES or value["metric_spec"]["success_label"] != SUCCESS_LABEL:
        raise ValueError("unsupported Selenia City profile")
    validate_engine_versions(value["engine_versions"], ENGINE_VERSIONS)
