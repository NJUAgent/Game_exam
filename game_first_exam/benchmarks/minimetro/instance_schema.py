"""Trusted stdlib-only Mini Metro evaluation contract."""
from config_schema import validate_engine_versions

BENCHMARK = "minimetro"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"engine_versions", "revision", "native_max_steps", "map_version", "fixed_ticks"}
PROFILES = {"player-fast-rgb-v1"}
METRICS = {"deliveries"}
REDUCERS = {("family_macro", "1.0.0")}
REVISION = "09ff4df952f41fffafee60363fab9d6e8ca9c6a5"
VERSIONS = {"gymnasium": "1.3.0", "pygame-ce": "2.5.7", "numpy": "2.5.1",
            "shapely": "2.1.2", "shortuuid": "1.0.13", "pillow": "11.3.0"}
METRIC = {"primary": "deliveries", "reducer": "family_macro", "reducer_version": "1.0.0",
          "success_label": "first_delivery"}
TASKS = {
    "classic": "5140555fcbb17fc79c3c4965e193444c9582e89d883ddf384cc1b97b159200e8",
    "river": "1efeacdf1b5f7cdb8f98e77756c2b8ccee28ae534487432f8fac96c0dfba1efd",
    "delta": "453c404fab4346fca19098100d1c083a5f01ecabafc2b7e6701951545fc004e9",
    "lake": "55e05fa8e93e52e6f554e03a199e3ce0499af72d1402121453e448548da29c89",
}


def validate(value):
    validate_engine_versions(value["engine_versions"], VERSIONS)
    family = value["family"]
    if family not in TASKS or value["env_id"] != f"PlayerPixelEnv-{family}-v1":
        raise ValueError("unknown map or environment")
    if value["revision"] != REVISION or value["metric_spec"] != METRIC or value["max_steps"] is not None:
        raise ValueError("expected native delivery evaluation")
    for key, expected in (("native_max_steps", 36000), ("fixed_ticks", 6), ("map_version", 1)):
        if type(value[key]) is not int or value[key] != expected:
            raise ValueError(f"unsupported {key}")
