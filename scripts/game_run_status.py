"""Propagate optional GameRecords failures without changing Harbor's result files."""
import json
import sys
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

PLUGIN = "game_harbor:GameRecords"
_jobs: ContextVar[list[Path] | None] = ContextVar("game_report_jobs", default=None)


def requested(args):
    return any(value == "--plugin=" + PLUGIN or
               (value == "--plugin" and args[i + 1:i + 2] == [PLUGIN])
               for i, value in enumerate(args))


def validate_request(config, paths):
    """Apply the single-attempt report contract to both preview and final Harbor jobs."""
    from task_conventions import mode_of
    if (config.n_samples != 1 or len(config.agents) != 1 or config.retry.max_retries != 0
            or config.is_regrade or config.install_only or config.verifier.disable):
        raise ValueError("game reports require one agent, one attempt, verification and no automatic retries")
    modes = {mode_of(path) for path in paths}
    if not modes:
        raise ValueError("no game tasks")
    if len(modes) != 1:
        raise ValueError("game reports require one execution mode; select --standard, --privileged or --realtime")


@contextmanager
def observe_reports():
    # Harbor runs the plugins in a child asyncio context. Share only this invocation's list.
    jobs = []
    token = _jobs.set(jobs)
    try:
        yield jobs
    finally:
        _jobs.reset(token)


def set_report_job(path):
    jobs = _jobs.get()
    if jobs is not None:
        jobs.append(Path(path).absolute())


def report_complete(summary):
    return (isinstance(summary, dict) and summary.get("report_status") == "complete"
            and summary.get("score_complete") is True and summary.get("evidence_complete") is True)


def check_report(jobs):
    from harbor.models.trial.result import TrialResult
    from game_evidence import finished_job, require_finished_trial

    if len(jobs) != 1:
        print("Expected one GameRecords job. Check Harbor job.log.", file=sys.stderr)
        return 1
    job = jobs[0]
    try:
        provenance = json.loads((job / "game-provenance.json").read_bytes())
        if not report_complete(provenance) or provenance.get("status") != "complete":
            detail = None
            if isinstance(provenance, dict):
                detail = provenance.get("report_status") or provenance.get("status")
            raise ValueError(f"GameRecords {detail or 'status missing'}")
        summary = json.loads((job / "game-report/summary.json").read_bytes())
        if not report_complete(summary) or summary.get("complete") is not True:
            raise ValueError("missing or incomplete game report")
        result = finished_job(job, summary.get("expected_trials"))
        paths = list(job.glob("*/result.json"))
        if summary.get("job_id") != str(result.id) or len(paths) != result.n_total_trials:
            raise ValueError("missing, incomplete or mismatched game report")
        # A prior summary must not mask an interrupted or replaced trial.
        for path in paths:
            require_finished_trial(TrialResult.model_validate_json(path.read_bytes()), summary["job_id"])
    except (OSError, ValueError) as error:
        print(f"{error}. Inspect {job}/game-provenance.json and job.log", file=sys.stderr)
        return 1
    return 0
