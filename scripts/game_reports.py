#!/usr/bin/env python3
"""Derived game scores from Harbor evidence; never schedules or runs trials."""

from __future__ import annotations

import csv
import json
import math
import re
import sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "game_first_exam/runtime"))
from config_schema import validate_metric_spec
from game_runtime import (
    RUNNER_VERSION,
    frozen_instance_metadata,
    report_scope,
    validate_report_code,
)
from reducers import resolve
from game_conditions import group_keys, report_record
from write_task_results import load_json, not_a_result


# These already-frozen labels explicitly declare that binary success is absent.
# Resolve their semantics without changing native rewards or old task images.
NO_BINARY_SUCCESS_LABELS = frozenset({
    'not_applicable', 'not_defined', 'no_uniform_binary_success', 'no common native binary success',
})
VIEWER_AGENT = "agents.cua.viewer:ViewerAgent"


def _viewer_scope(operator):
    """The locked operator option labels the session. It cannot prove who used the desktop."""
    if operator not in ("external", "window-test"):
        raise ValueError("unknown desktop operator")
    return dict(operator=operator, operator_verified=False, window_test=operator == "window-test",
                model_attribution_allowed=False)


def _viewer_attribution(result, gaps):
    agent = (result.get("config") or {}).get("agent") or {}
    if VIEWER_AGENT not in (agent.get("name"), agent.get("import_path")):
        return {}
    # Harbor stores -a module:Class in name. A custom display name alone is not identity.
    from harbor.models.trial.config import AgentConfig
    from game_agent_config import effective_agent_id
    config = AgentConfig.model_validate(agent)
    if effective_agent_id(config) != VIEWER_AGENT:
        return {}
    operator = config.kwargs.get("operator", "external")
    metadata = (result.get("agent_result") or {}).get("metadata") or {}
    viewer = metadata.get("viewer")
    if not isinstance(viewer, dict) or not {"operator", "operator_verified"} <= viewer.keys():
        gaps.append("viewer_operator_metadata_missing")
    elif viewer["operator"] != operator or viewer["operator_verified"] is not False:
        gaps.append("viewer_operator_metadata_conflict")
    return _viewer_scope(operator)


def _agent_termination(result, gaps):
    """Read optional Harbor AgentContext fields. Never infer a stop from the game score."""
    metadata = (result.get("agent_result") or {}).get("metadata") or {}

    def reason(key):
        value = metadata.get(key)
        return value if isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.:-]{0,63}", value) else None

    complete = metadata.get("trajectory_complete")
    if complete is False:
        gaps.append("agent_trajectory_incomplete")
    return dict(agent_stop_reason=reason("agent_stop_reason"), model_finish_reason=reason("model_finish_reason"),
                trajectory_complete=complete if isinstance(complete, bool) else None)


def output_collected(trial):
    """An empty submission can be a native failure. A failed copy has no grade."""
    from harbor.models.trial.artifact_manifest import ArtifactManifest

    artifacts = trial / "artifacts"
    manifest = artifacts / "manifest.json"
    dest = artifacts / "app/output"
    try:
        if manifest.is_symlink() or any(
            p.is_symlink() or not p.is_dir() for p in (artifacts, dest.parent, dest)
        ):
            return False
        entries = ArtifactManifest(entries=json.loads(manifest.read_text())).entries
        matches = [e for e in entries if e.destination == "artifacts/app/output"
                   or (e.service in (None, "main") and e.source.rstrip("/") == "/app/output")]
        if len(matches) != 1:
            return False
        entry = matches[0]
        return (entry.service in (None, "main") and entry.source == "/app/output/"
                and entry.destination == "artifacts/app/output" and entry.type == "directory"
                and not entry.exclude and entry.status in ("ok", "empty")
                and (entry.status != "empty" or not any(dest.iterdir())))
    except (OSError, ValueError, TypeError):
        return False


def grading_issue(rewards, metrics, final, primary, verifier, mode=None, *, benchmark=None):
    """Game validity is separate from both the score and Harbor execution policy."""
    category = metrics.get("error_category") or final.get("error_category")
    if category or any(rewards.get(k) for k in ("infra_error", "grader_error", "environment_error", "sim_error")):
        return category or "infrastructure", final.get("reason") or "Verifier reported an error"
    if any(s.get("result_valid", 1) != 1 for s in (rewards, metrics, final)):
        return "evidence", "Verifier rejected this result"
    if primary is None:
        return None
    if not verifier or not metrics or not final or rewards.get("result_valid") != 1:
        return "evidence", "Incomplete verifier evidence"
    if verifier != rewards:
        return "evidence", "Harbor rewards differ from verifier/reward.json"
    steps = rewards.get("steps")
    if (type(steps) not in (int, float) or not math.isfinite(steps)
            or steps < 0 or int(steps) != steps or rewards.get("success") not in (0, 1)):
        return "evidence", "Invalid or missing steps or success indicator"
    native = metrics.get("native_metrics") or {}
    score = native.get(primary) if isinstance(native, dict) else None
    if (type(score) not in (int, float) or not math.isfinite(score)
            or score != rewards.get("primary_score") or score != metrics.get("primary_score", score)
            or metrics.get("primary_metric", primary) != primary):
        return "evidence", "Inconsistent or missing primary score"
    if any(metrics[k] != rewards.get(k) for k in ("success", "steps", "return") if k in metrics):
        return "evidence", "Verifier metrics differ from rewards"
    # A rejected replay can have a successful prefix. Its verifier explicitly
    # replaces the prefix metrics with the task's invalid-submission score.
    rejected = metrics.get("execution_mode") == "privileged" and metrics.get("reason") == "bad_trajectory"
    if mode and metrics.get("execution_mode", mode) != mode:
        return "evidence", "Verifier execution mode differs from task"
    if rejected and (rewards.get("success") != 0 or score != 0 or not metrics.get("submission_error")):
        return "evidence", "Inconsistent rejected trajectory"
    if any(final[k] != rewards.get(k) for k in ("steps", "return") if k in final):
        return "evidence", "Final counters differ from verifier rewards"
    if not rejected and (final.get("metrics") != native
                         or ("success" in final and final["success"] != rewards.get("success"))):
        if benchmark:
            from game_schemas import load_contract
            try:
                check = getattr(load_contract(benchmark), "report_verdict", None)
                if check and check(final, metrics, rewards):
                    return None
            except (KeyError, ValueError, TypeError, OverflowError, AttributeError):
                pass
        return "evidence", "Final state differs from verifier metrics"
    return None


def _success_availability(record, trusted=None):
    """Bind verifier flags to the planned policy, including older frozen records."""
    declared = record.get("success_available")
    if any(value is not None and type(value) is not bool for value in (declared, trusted)):
        raise ValueError("trusted success availability must be boolean")
    if record["metric_spec"]["success_label"] in NO_BINARY_SUCCESS_LABELS:
        if declared is True:
            raise ValueError("reporting policy contradicts frozen metric definition")
        declared = False
    if trusted is not None and declared is not None and trusted != declared:
        raise ValueError("trusted success availability contradicts frozen metric definition")
    return trusted if declared is None else declared


def summarize_trial(path, *, require_output=False, planned=None, record=None, enforce=False, job_id=None):
    result = json.loads(path.read_text())
    rewards = (result.get("verifier_result") or {}).get("rewards") or {}
    issue = None
    gaps = []
    if planned is not None or "trial_uri" in result:
        from game_evidence import read_result, require_finished_trial
        native, issue = read_result(path, result, planned)
        if job_id is not None:
            require_finished_trial(native, job_id)
        if native.config.agent.model_name and not native.agent_info.model_info:
            gaps.append("model_identity_missing")
        if not native.agent_info.version or native.agent_info.version == "unknown":
            gaps.append("agent_version_unknown")
    elif result.get("reward_valid") is False or result.get("exception_info"):
        issue = ("evidence", "Missing or invalid Harbor policy evidence")
    final = load_json(path.parent / "artifacts/data/final.json") or load_json(path.parent / "verifier/final.json")
    metrics = load_json(path.parent / "verifier/metrics.json")
    primary = record["metric_spec"]["primary"] if record else None
    verifier = load_json(path.parent / "verifier/reward.json") if record else None
    mode = record.get("conditions", {}).get("mode") if record else None
    issue = issue or grading_issue(rewards, metrics, final, primary, verifier, mode,
                                   benchmark=record.get("benchmark") if record else None)
    if not issue and record and "instance_sha256" in record and final.get("instance_sha256") != record["instance_sha256"]:
        issue = ("evidence", "Final state belongs to a different or unidentified frozen instance")
    if not issue:
        # Exception policy was resolved above. Reuse the existing account,
        # gateway and missing-reward checks for losses and wins alike.
        failure = not_a_result(path.parent, {}, rewards)
        if failure:
            issue = ("infrastructure", failure)
    if require_output and not output_collected(path.parent):
        gaps.append("output_transfer_missing_or_invalid")
        issue = ("infrastructure", "Missing or invalid Harbor transfer of /app/output/")
    if record:
        if rewards.get("resource_monitor_missing") != 0:
            gaps.append("resource_monitor_missing")
        if enforce and rewards.get("resource_enforced") != 1:
            gaps.append("resource_enforcement_missing")
        limits = load_json(path.parent / "verifier/resource_limits.json")
        if (limits.get("enforced") not in (0, 1) or limits.get("enforced") != rewards.get("resource_enforced")
                or limits.get("record_problems") or not (limits.get("monitor") or {}).get("n_samples")):
            gaps.append("resource_record_missing_or_inconsistent")
    error_category, reason = issue or (None, None)
    status = "not_a_result" if issue else "success" if rewards.get("success") == 1 else "fail"
    native_metrics = metrics.get("native_metrics", final.get("metrics")) or {}
    if not isinstance(native_metrics, dict):
        raise ValueError("trusted native metrics must be an object")
    declarations = [source[key] for source, key in
                    ((metrics, "success_available"), (native_metrics, "success_applicable"))
                    if key in source]
    if any(type(value) is not bool for value in declarations):
        raise ValueError("trusted success availability must be boolean")
    if len(set(declarations)) > 1:
        raise ValueError("contradictory trusted success availability")
    success_available = declarations[0] if declarations else None
    if record:
        success_available = _success_availability(record, success_available)
    # A native score without a binary outcome is neither a win nor a loss.
    # The raw Harbor reward remains untouched (it may use a numeric sentinel).
    if success_available is False and status != "not_a_result":
        status = "scored"
    attribution = _viewer_attribution(result, gaps)
    if record and record.get("benchmark"):
        from benchmark_tools.direct_evidence import inspect_trial, recording_status
        direct = inspect_trial(path.parent, result, record["benchmark"])
        if direct.get("direct_execution") == "invalid_evidence":
            gaps.append("direct_evidence_missing_or_inconsistent")
        if direct:
            attribution.update(direct, recording=recording_status(path.parent),
                               model_attribution_allowed=direct["direct_execution"] == "verified")
    return {
        **attribution,
        **_agent_termination(result, gaps),
        "harbor_reward_valid": result.get("reward_valid"),
        "agent_info": result.get("agent_info"),
        "evidence_gaps": gaps,
        "evidence_complete": not gaps and error_category != "evidence",
        "score_valid": status != "not_a_result",
        "success_available": success_available,
        "error_category": error_category,
        "outcome_class": error_category or ("success" if status == "success" else "native_score" if status == "scored" else "game_failure"),
        "model_usage": {
            k: (result.get("agent_result") or {}).get(k)
            for k in ("n_input_tokens", "n_output_tokens", "n_cache_tokens", "cost_usd")
        },
        "task": result.get("task_name", "").rsplit("/", 1)[-1],
        "trial": path.parent.name,
        "valid": status != "not_a_result",
        "status": status,
        "invalid_reason": reason,
        "success": None if success_available is False else rewards.get("success"),
        "steps": rewards.get("steps"),
        "return": rewards.get("return"),
        "native_metrics": native_metrics,
        "invalid_actions": final.get("invalid_actions"),
        "terminal_reason": final.get("reason"),
        "elapsed_seconds": final.get("elapsed_seconds"),
        "resource_monitor_missing": rewards.get("resource_monitor_missing"),
        "resource_enforced": rewards.get("resource_enforced"),
        "exception": (result.get("exception_info") or {}).get("exception_type"),
        "artifacts": str(path.parent / "artifacts"),
    }


def aggregate(trials, records):
    unexpected = {row["task"] for row in trials} - records.keys()
    if unexpected:
        raise ValueError(f"trials outside frozen suite: {sorted(unexpected)}")
    by_task = {}
    for row in trials:
        if row["task"] in by_task:
            raise ValueError(f"multiple attempts for {row['task']}; void infrastructure attempts explicitly first")
        by_task[row["task"]] = row
    groups = {}
    for name, key in group_keys(records):
        record = records[name]
        validate_metric_spec(record["metric_spec"])
        profile = record.get('observation_profile')
        conditions = record.get("conditions", {})
        macro_by = record.get("macro_by", "family")
        macro_family = record.get("macro_family", record["family"])
        group = groups.setdefault(
            key,
            {
                "benchmark": record["benchmark"],
                "observation_profile": profile,
                "conditions": conditions,
                "macro_by": macro_by,
                "submission_rejections": 0,
                "expected": 0,
                "valid": 0,
                "missing": 0,
                "infra_errors": 0,
                "environment_errors": 0,
                "infrastructure_errors": 0,
                "evidence_errors": 0,
                "metric_spec": record["metric_spec"],
                "successes": 0,
                "success_available": _success_availability(record),
                "success_label": record["metric_spec"]["success_label"],
                "primary_metric": record["metric_spec"]["primary"],
                "families": {},
                "rows": [],
            },
        )
        if group["metric_spec"] != record["metric_spec"]:
            raise ValueError("incompatible metric definitions within benchmark")
        if (group["conditions"] != conditions or group["macro_by"] != macro_by
                or group["observation_profile"] != profile or group["benchmark"] != record["benchmark"]):
            raise ValueError(f"ambiguous reporting group {key}")
        group["expected"] += 1
        family = group["families"].setdefault(macro_family, {"expected": 0, "rows": []})
        family["expected"] += 1
        row = by_task.get(name)
        if row is None:
            group["missing"] += 1
            continue
        row.update(group=key, conditions=conditions, macro_family=macro_family)
        row.update({k: record[k] for k in ("benchmark", "family", "seed", "digest")})
        row["observation_profile"] = profile
        if "instruction" in record:
            info = record["instruction"]
            row.update(agent_type=info.get("agent_type"), instruction_source=info["source"],
                       selected_by=info["selected_by"], default_instruction_sha256=info.get("default_sha256"),
                       source_instruction_sha256=info.get("source_sha256"),
                       instruction_sha256=info["effective_sha256"],
                       harbor_instruction_sha256=info.get("harbor_instruction_sha256"))
        row["primary_metric"] = group["primary_metric"]
        row["primary_score"] = row["native_metrics"].get(group["primary_metric"])
        available = _success_availability(record, row.get("success_available"))
        row["success_available"] = True if available is None else available
        if not row["success_available"]:
            row["success"] = None
            if row["valid"]:
                row["status"], row["outcome_class"] = "scored", "native_score"
        if not row["valid"]:
            if row.get("error_category") == "submission":
                group["submission_rejections"] += 1
                continue
            group["infra_errors"] += 1
            category = row.get("error_category") or "infrastructure"
            group[
                {"environment": "environment_errors", "evidence": "evidence_errors"}.get(
                    category, "infrastructure_errors"
                )
            ] += 1
            continue
        if type(row["primary_score"]) not in (int, float) or not math.isfinite(row["primary_score"]):
            raise ValueError(f"missing or nonfinite primary score in valid trial: {name}")
        group["valid"] += 1
        group["successes"] += int(row["success"] == 1)
        group["rows"].append(row)
        family["rows"].append(row)
    for group in groups.values():
        rows = group.pop("rows")
        group["complete"] = group["valid"] == group["expected"]
        group["mean_primary_score"] = mean(row["primary_score"] for row in rows) if rows else None
        availability = [row.get("success_available", True) for row in rows]
        if any(type(value) is not bool for value in availability) or len(set(availability)) > 1:
            raise ValueError("incompatible binary-success availability within benchmark")
        group["success_available"] = next(iter(availability), group["success_available"])
        if group["success_available"] is False:
            group["successes"] = None
        group["success_rate"] = group["successes"] / group["valid"] if rows and group["success_available"] else None
        group["mean_steps"] = mean(row["steps"] for row in rows) if rows else None
        observed = []
        for family in group["families"].values():
            selected = family.pop("rows")
            family["valid"] = len(selected)
            family["successes"] = sum(row["success"] == 1 for row in selected) if group["success_available"] else None
            family["mean_primary_score"] = mean(row["primary_score"] for row in selected) if selected else None
            if selected:
                observed.append(family["mean_primary_score"])
        group["macro_primary_score"] = mean(observed) if group["complete"] else None
        group["observed_macro_primary_score"] = mean(observed) if observed else None
        spec = group["metric_spec"]
        extra = resolve(spec["reducer"], spec["reducer_version"])(rows, group["complete"])
        if extra.keys() & group.keys():
            raise ValueError("reducer cannot overwrite common completeness/accounting fields")
        group.update(extra)
    valid = sum(group["valid"] for group in groups.values())
    return {
        "benchmarks": groups,
        "expected_trials": len(records),
        "valid_trials": valid,
        "complete": valid == len(records),
    }


def write_report(job, snapshot, output=None, configuration_link="suite-snapshot.json", *, require_output=False,
                 planned=None, enforce=False, network_policies=None):
    validate_report_code(snapshot)
    output_dir = Path(output) if output is not None else job
    output_dir.mkdir(parents=True, exist_ok=True)
    trials = []
    for path in sorted(job.glob("*/result.json")):
        lock = planned[path.parent.name] if planned is not None else None
        record = snapshot["tasks"][lock.task.name] if lock else None
        row = summarize_trial(path, require_output=require_output, planned=lock, record=record,
                              enforce=enforce, job_id=snapshot.get("job_id"))
        if snapshot.get("instructions_complete") is False:
            row["evidence_gaps"].append("legacy_instruction_delivery_unverified")
            row["evidence_complete"] = False
        if network_policies is not None:
            from game_evidence import network_record
            row["network"] = network_record(lock, network_policies.get(path.parent.name),
                                            inference_host=snapshot.get("harbor_inference_host"),
                                            require_isolation=snapshot.get("require_isolation", False))
            if row["network"] is None:
                row["evidence_gaps"].append("network_policy_missing_or_inconsistent")
                row["evidence_complete"] = False
            elif row["network"]["unknown_model_hosts"]:
                row["evidence_gaps"].append("network_grant_source_unknown")
                row["evidence_complete"] = False
        trials.append(row)
    if planned is not None:
        identities = [row["agent_info"] for row in trials if row["valid"]]
        for field in ("name", "version", "model_info"):
            known = [info[field] for info in identities if info.get(field) not in (None, "unknown", "")]
            if any(value != known[0] for value in known[1:]):
                raise ValueError(f"cannot pool different observed agent {field} values")
    summary = {
        **snapshot,
        "report_runner_version": RUNNER_VERSION,
        "trials": trials,
        **aggregate(trials, snapshot["tasks"]),
    }
    # Harbor game reports bind one Agent configuration per job. Keep native
    # scores and audit coverage separate from attribution to an external model.
    viewer = snapshot["agent"] == VIEWER_AGENT
    if viewer:
        scope = _viewer_scope(snapshot.get("operator", trials[0].get("operator") if trials else "external"))
        if any(row.get("operator") != scope["operator"] for row in trials):
            raise ValueError("cannot pool different desktop operators")
        summary.update(scope)
        for group in summary["benchmarks"].values():
            group.update(scope)
    summary["evidence_complete"] = (
        snapshot.get("images_complete") is True and len(trials) == len(snapshot["tasks"])
        and all(row["evidence_complete"] for row in trials)
    )
    summary["score_complete"] = summary["complete"]  # Historical coverage flag.
    if any("direct_execution" in row for row in trials):
        summary["model_attribution_allowed"] = (summary["evidence_complete"] and
            all(row.get("direct_execution") == "verified" for row in trials))
    summary["report_status"] = (
        "score_incomplete" if not summary["score_complete"] else
        "audit_incomplete" if not summary["evidence_complete"] else "complete"
    )
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    fields = [
        "task",
        "benchmark",
        "observation_profile",
        "agent_type",
        "instruction_source",
        "selected_by",
        "default_instruction_sha256",
        "source_instruction_sha256",
        "instruction_sha256",
        "harbor_instruction_sha256",
        "family",
        "group",
        "macro_family",
        "seed",
        "valid",
        "harbor_reward_valid",
        "evidence_complete",
        "evidence_gaps",
        "status",
        "invalid_reason",
        "success",
        "success_available",
        "primary_metric",
        "primary_score",
        "return",
        "steps",
        "terminal_reason",
        "agent_stop_reason",
        "model_finish_reason",
        "trajectory_complete",
        "elapsed_seconds",
        "resource_monitor_missing",
        "resource_enforced",
        "invalid_actions",
        "error_category",
        "outcome_class",
        "digest",
        "trial",
    ]
    if viewer:
        fields.extend(scope)
    with (output_dir / "episodes.csv").open("w", newline="") as output:
        writer = csv.DictWriter(output, fields, extrasaction="ignore")
        writer.writeheader()
        for row in trials:
            writer.writerow({**row, "evidence_gaps": ",".join(row["evidence_gaps"])})
    fmt = lambda value: "—" if value is None else f"{value:.4f}"
    identity = f"Suite {snapshot['suite']} · Agent {snapshot['agent']}"
    if viewer:
        identity += f" · Operator {scope['operator']} (identity unverified)"
        label = "Window integration test only." if scope["window_test"] else "External desktop session."
        identity += f"\n\n**{label}** These game scores cannot be attributed to a specific model."
    else:
        identity += f" · Model {snapshot['model'] or '—'}"
    if network_policies is not None:
        identity += "\n\nContainer network policies are recorded per trial in summary.json. " \
                    "They do not describe host-side requests or actual traffic."
    lines = [
        "# Game evaluation",
        "",
        identity,
        "",
        f"**{summary['report_status']}** · {summary['valid_trials']}/{summary['expected_trials']} valid episodes",
        f"Score coverage complete = {summary['score_complete']} · Audit evidence complete = {summary['evidence_complete']}",
        "",
        "| Benchmark | Conditions | Valid / planned | Primary metric | Observed mean | Complete macro (unit) | Success definition | Successes |",
        "| --- | --- | ---: | --- | ---: | ---: | --- | ---: |",
    ]
    notes = []
    for benchmark, group in summary["benchmarks"].items():
        successes = f"{group['successes']}/{group['valid']}" if group['success_available'] else "not applicable"
        conditions = ", ".join(f"{k}={v}" for k, v in group["conditions"].items())
        lines.append(
            f"| {benchmark} | {group['observation_profile']} {conditions} | {group['valid']}/{group['expected']} | {group['primary_metric']} | "
            f"{fmt(group['mean_primary_score'])} | {fmt(group['macro_primary_score'])} ({group['macro_by']}) | "
            f"{group['success_label']} | {successes} |"
        )
        if "crafter_score" in group:
            notes += [
                "",
                f"Crafter achievement score: {fmt(group['crafter_score'])} (0–100); individual achievement rates in summary.json.",
                "",
            ]
    lines += notes
    lines += [
        "",
        "No cross-benchmark score is computed. A Crafter milestone failure is still a valid achievement score.",
        "Native score-only profiles have no binary success rate; unavailable is not a failed game.",
        "One fresh session per frozen instance; no automatic retries. Valid failures remain counted.",
        "Environment faults, infrastructure failures and invalid evidence are separate invalid outcomes, not model failures.",
        "Live grading trusts the isolated simulator and collection boundary. Privileged grading independently replays the submitted actions in the verifier.",
        "File-submission games independently compile/evaluate collected programs or designs with their trusted native referee; agent-written scores are not used.",
        "Partial observed means are labelled; complete macro scores require every planned episode to be valid.",
        "Instruction hashes distinguish Exam sources, the staged file and Harbor Task.instruction before Agent processing.",
        ("Harbor records the window bridge. The desktop operator and external model usage are unverified."
         if viewer else "This is a fixed-model game integration track, not the original RL training protocol or an official leaderboard reproduction."),
        "",
        f"[Episode CSV](episodes.csv) · [Full summary and evidence paths](summary.json) · [Harbor run lock]({configuration_link})",
    ]
    (output_dir / "REPORT.md").write_text("\n".join(lines) + "\n")
    return summary


def write_harbor_report(job):
    """Read task identity and run settings from Harbor's lock, not a second run snapshot."""
    import hashlib
    from game_evidence import PROVENANCE_SCHEMA, agent_identity, delivery_record, finished_job, read_job
    from game_instances import validate_instance
    from task_conventions import mode_of, task_toml
    from game_instructions import instruction_record, simulator_view

    job = Path(job).resolve()
    provenance = json.loads((job / "game-provenance.json").read_text())
    schema = provenance.get("schema")
    if schema not in (None, "game-provenance/1.0", "game-provenance/1.1", "game-provenance/1.2", "game-provenance/1.3", PROVENANCE_SCHEMA):
        raise ValueError("unknown game provenance schema")
    current = schema in ("game-provenance/1.1", "game-provenance/1.2", "game-provenance/1.3", PROVENANCE_SCHEMA)
    config, lock, planned = read_job(job)
    native = finished_job(job, len(lock.trials))
    instances = {p.task.name: json.loads((p.task.path / "tests/instance.json").read_bytes()) for p in lock.trials}
    if schema in ("game-provenance/1.3", PROVENANCE_SCHEMA) or "report_scope" in provenance:
        expected = report_scope((v["benchmark"] for v in instances.values()), agent_identity(config.agents[0]))
        if provenance.get("report_scope") != expected:
            raise ValueError("report scope differs from the locked Harbor selection")
    validate_report_code(provenance)
    records = {}
    for plan in lock.trials:
        task = plan.task
        instance = instances[task.name]
        validate_instance(instance)
        records[task.name] = report_record(instance, mode_of(task.path), task.digest)
        task_config = task_toml(task.path)
        # Legacy jobs cannot attest the material delivered to Harbor by adding hashes after the run.
        records[task.name]["instruction"] = (
            delivery_record(task.path, task_config, config) if current else
            instruction_record(task.path, task_config, agent_identity(plan.agent))
        )
        record = records[task.name]
        selection = record["instruction"]
        if selection.get("agent_type") in ("direct_llm", "direct_vlm"):
            record["conditions"]["agent_type"] = selection["agent_type"]
            profile = simulator_view(instance["benchmark"], selection)
            if profile:
                record["source_observation_profile"] = record["observation_profile"]
                record["observation_profile"] = profile
                record["interface"].update(observation_profile=profile, images=selection["agent_type"] == "direct_vlm")
            if instance["benchmark"] in ("openra_rl", "openttd_bench"):
                # Keep outer match/settlement steps separate from the player's protocol.
                record["schedule_interface"] = report_record(instance, mode_of(task.path), task.digest)["interface"]
                live = instance["benchmark"] == "openra_rl"
                record["interface"].update(action_mode="text", action_method="callback" if live else "company_command",
                                           timing="native-wall-clock" if live else "action-stepped")
        record["instance_sha256"] = frozen_instance_metadata(instance)["instance_sha256"]
    if (current or "instructions" in provenance) and provenance.get("instructions") != {
        name: record["instruction"] for name, record in records.items()
    }:
        raise ValueError("instruction evidence differs from the locked Harbor tasks")
    images = provenance.get("runtime_images", {})
    image_path = job / "runtime-images.json"
    image_record = load_json(image_path)
    images_complete = bool(
        images.get("complete") is True and image_record.get("complete") is True
        and hashlib.sha256(image_path.read_bytes()).hexdigest() == images.get("sha256")
        and all(image_record.get("coverage", {}).get(name, {}).get("complete") is True
                for name in planned)
    )
    agent = config.agents[0]
    context = {
        "suite": config.job_name,
        "job_id": str(native.id),
        "agent": agent_identity(agent),
        "model": agent.model_name,
        "images_complete": images_complete,
        "instructions_complete": current,
        "harbor_version": lock.harbor.version,
        "tasks": records,
        "report_scope": provenance.get("report_scope"),
        "report_code_sha256": provenance["report_code_sha256"],
        "configuration_source": "../config.json",
        "lock_source": "../lock.json",
    }
    if context["agent"] == VIEWER_AGENT:
        context["operator"] = agent.kwargs.get("operator", "external")
    runtime = provenance.get("runtime", {})
    policies = None
    if schema in ("game-provenance/1.2", "game-provenance/1.3", PROVENANCE_SCHEMA):
        policies = runtime.get("network_policies") or {}
        if schema == PROVENANCE_SCHEMA:
            # Derive the requirement from the verified task locks. An absent
            # or edited runtime label must not turn off evidence checking.
            modes = {"public" if task_toml(p.task.path)["agent"].get("network_mode") == "public"
                     else "restricted" for p in lock.trials}
            if modes != {runtime.get("game_network")}:
                policies = {}
            context["require_isolation"] = "restricted" in modes
        context["agent_extra_allowed_hosts"] = list(agent.extra_allowed_hosts)
        context["harbor_inference_host"] = runtime.get("harbor_inference_host")
        if runtime.get("agent_extra_allowed_hosts") != context["agent_extra_allowed_hosts"]:
            policies = {}
    enforce = runtime.get("resource_enforcement_requested") == 1
    return write_report(job, context, output=job / "game-report", configuration_link="../lock.json",
                        require_output=True, planned=planned, enforce=enforce, network_policies=policies)


def main():
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    args = parser.parse_args()
    summary = write_harbor_report(args.job)
    print(json.dumps(summary["benchmarks"], indent=2))
    return 0 if summary["report_status"] == "complete" else 1


if __name__ == "__main__":
    sys.exit(main())
