"""Frozen CPU PWEnv profiles for the five native Powderworld tasks."""
from typing import NamedTuple

from config_schema import mapping, validate_engine_versions

BENCHMARK = "powderworld"
SCHEMA_VERSION = "1.0.0"
FIELDS = {"source_commit", "engine_versions", "calibration"}
METRICS = {"native_return"}
PROFILES = {"native-elems-v1"}
REDUCERS = {("family_macro", "1.0.0")}
CAPABILITIES = {"images": False, "action_mode": "text", "timing": "action-stepped", "native_truncation": False}
SOURCE_COMMIT = "100770995c8f436c97a759566865e72090161bbf"
ENGINE_VERSIONS = {"powderworld": "1.0.0", "torch": "2.6.0", "numpy": "1.26.4", "gym": "0.26.2", "scikit-image": "0.24.0"}
HORIZON = 200


class Goal(NamedTuple):
    generator: str
    area: int  # Native reward denominator, including fixed walls.
    capacity: int  # Family upper bound before accounting for the frozen layout.


GOALS = {
    "plant-gas-burn": Goal("PWTaskGenPlantGasBurn", 4096, 62 * 62),
    "preserve-ice": Goal("PWTaskGenPreserveIce", 4096, 62 * 62),
    "make-plant-spread-wood": Goal("PWTaskGenMakePlantSpreadWood", 4096, 62 * 62),
    "water-move": Goal("PWTaskGenWaterMove", 256, 14 * 15),
    "build-kangaroo-bridge": Goal("PWTaskGenBuildKangarooBridge", 256, 30),
}


def match_limit(instance):
    if instance["family"] == "build-kangaroo-bridge":
        return instance["calibration"]["initial_kangaroos"]
    return GOALS[instance["family"]].capacity


def validate(value):
    goal = GOALS.get(value["family"])
    if goal is None or value["env_id"] != goal.generator or value["source_commit"] != SOURCE_COMMIT:
        raise ValueError("unexpected Powderworld task or engine")
    calibration = value["calibration"]
    if calibration is None:
        raise ValueError("Powderworld requires a calibrated instance")
    fields = {"baseline", "reference"}
    if value["family"] == "build-kangaroo-bridge":
        fields.add("initial_kangaroos")
    mapping(calibration, fields, label="calibration")
    limit = match_limit(value)
    if type(limit) is not int or not 0 < limit <= goal.capacity:
        raise ValueError("invalid Powderworld target capacity")
    base, ref = calibration["baseline"], calibration["reference"]
    if (value["max_steps"] != HORIZON or type(base) is not int or type(ref) is not int
            or not 0 <= base < ref <= HORIZON * limit):
        raise ValueError("invalid Powderworld calibration or horizon")
    if value["capabilities"] != CAPABILITIES or value["metric_spec"]["success_label"] != "above_passive":
        raise ValueError("unexpected Powderworld capabilities or completion label")
    validate_engine_versions(value["engine_versions"], ENGINE_VERSIONS)


def success(calibration, cells):
    return len(cells) == HORIZON and sum(cells) > calibration["baseline"]
