"""Host-side reporting dimensions. No dependencies on game engines or Harbor."""
import tomllib
from functools import cache
from pathlib import Path
from urllib.parse import quote
from game_registry import list_benchmarks
from game_exams import effective_interface

RULES = Path(__file__).resolve().parents[1] / "configs/game_reporting.toml"


@cache
def reporting_rules():
    rules = tomllib.loads(RULES.read_text())
    registry = {item.id for item in list_benchmarks()}
    for game, rule in rules.items():
        if not isinstance(rule, dict):
            raise ValueError(f"invalid reporting rules for {game}")
        fields = rule.get("group_by")
        objectives = rule.get("success_families")
        if "success_families" in rule and (
                "success_available" in rule or not isinstance(objectives, list) or not objectives
                or not all(isinstance(v, str) and v.strip() for v in objectives)
                or len(objectives) != len(set(objectives))):
            raise ValueError(f"invalid success families for {game}")
        if (game not in registry or not isinstance(fields, list)
                or rule.keys() - {"group_by", "macro_by", "success_available", "success_families"}
                or ("success_available" in rule and type(rule["success_available"]) is not bool)
                or not all(isinstance(k, str) and k.isidentifier() and k not in {"mode", "profile"}
                           for k in [*fields, rule.get("macro_by", "family")])
                or len(fields) != len(set(fields))):
            raise ValueError(f"invalid reporting rules for {game}")
    return rules


def report_record(instance, mode, digest):
    """Project only declared fields. Keep the original per-variation family for audit."""
    game = instance["benchmark"]
    rule = reporting_rules().get(game, {})
    conditions = {"mode": mode}
    for key in rule.get("group_by", ()):
        value = instance.get(key)
        if type(value) not in (str, int, bool) or value == "":
            raise ValueError(f"{game}: invalid reporting dimension {key}")
        conditions[key] = value
    macro_by = rule.get("macro_by", "family")
    macro_family = instance.get(macro_by)
    if not isinstance(macro_family, str) or not macro_family:
        raise ValueError(f"{game}: invalid macro dimension {macro_by}")
    interface = effective_interface(instance, mode)
    record = dict(benchmark=game, family=instance["family"], seed=instance["seed"],
                  digest=digest, metric_spec=instance["metric_spec"], interface=interface,
                  observation_profile=interface["observation_profile"],
                  conditions=conditions, macro_by=macro_by, macro_family=macro_family)
    if "success_available" in rule:
        record["success_available"] = rule["success_available"]
    if "success_families" in rule:
        record["success_by_family"] = True
        record["success_available"] = instance["family"] in rule["success_families"]
    return record


def group_keys(records):
    """Determine keys from the plan, never the subset of successful or completed trials."""
    values = {}
    for record in records.values():
        fields = values.setdefault(record["benchmark"], {})
        for k, v in {"profile": record.get("observation_profile"), **record.get("conditions", {})}.items():
            fields.setdefault(k, set()).add((type(v), v))
    for name, record in records.items():
        key = record["benchmark"]
        fields = values[key]
        conditions = record.get("conditions", {})
        if set(fields) != {"profile", *conditions} or "profile" in conditions:
            raise ValueError(f"inconsistent reporting dimensions for {name}")
        if len(fields["profile"]) > 1:
            key += "@" + quote(record.get("observation_profile") or "unspecified", safe="")
        for field, value in sorted(conditions.items()):
            if len(fields[field]) > 1:
                key += f"@{field}=" + quote(str(value), safe="")
        yield name, key
