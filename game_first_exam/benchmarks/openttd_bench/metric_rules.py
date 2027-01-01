"""OpenTTD accounting uses only the upstream company-zero verdict at the horizon."""
import json
from pathlib import Path


def checked_snapshot(native, evidence, year):
    config, receipt, snapshot = evidence
    if config != native:
        raise ValueError("Mismatched native instance")
    if (receipt["status"] != "reached" or receipt["horizon_year"] != year
            or snapshot["horizon_year"] != year or receipt["date"] != snapshot["date"]
            or snapshot["date"]["year"] != year):
        raise ValueError("Incomplete or mismatched settlement")
    if snapshot["accounting_snapshot"]["fresh"] is not True:
        raise ValueError("Stale accounts")
    companies = snapshot["companies"]
    expected = {"0"} if native["family"] == "O1" else {"0", "1", "2", "3"}
    if set(companies) != expected:
        raise ValueError("Incomplete company records")
    for company in companies.values():
        ledger = company.get("accounting") or {}
        if ledger.get("valid") and not (
            company["operating_profit"] == ledger["operating_profit"] == ledger["income"] + ledger["expenses"]
        ):
            raise ValueError("Inconsistent operating profit")
    return snapshot


def score_snapshot(native, evidence):
    from openttd_bench import grader
    from openttd_bench.tasks import two_towns_rail, versus_ai_rail

    spec = (two_towns_rail if native["family"] == "O1" else versus_ai_rail).spec(native["seed"])
    snapshot = checked_snapshot(native, evidence, spec.horizon_year)
    grader.check_scorable(spec, snapshot)
    outcome = grader.score(spec, snapshot, 0)
    scores = grader.metrics(spec, snapshot, 0, outcome)
    scores["exam_score"] = 100 * outcome.score
    scores["success"] = int(outcome.score == 1)
    return scores


def validate_metrics(final, instance):
    evidence = Path("/evidence")
    towns = json.loads((evidence / "towns.json").read_bytes())
    if towns["sha256"] != instance["initial_state_sha256"]:
        raise ValueError("Opening map mismatch")
    actual = score_snapshot(instance["native"], json.loads((evidence / "final.json").read_bytes()))
    check_seal(final, actual)


def check_seal(final, actual):
    if (final["steps"] != 1 or final["reason"] != "native_terminated" or final["truncated"]
            or final["metrics"] != actual or final["success"] != bool(actual["success"])
            or final["return"] != actual["exam_score"]):
        raise ValueError("Sealed railway score does not match the native verdict")
