"""Trusted one-shot execution. Scoring and playback never evaluate submitted code."""

import gzip
import hashlib
import json
import time
from pathlib import Path

from adapter import Adapter, digest
from metric_rules import driver_digest, record_control
from native_screen import ScreenError
from program import RuntimeStartupError, run


def save(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, allow_nan=False, separators=(",", ":")) + "\n")
    temp.replace(path)


def official(instance, directory, snapshot):
    directory = Path(directory)
    (directory / "started").touch(exist_ok=False)
    start = time.monotonic()
    g = Adapter(instance)
    try:
        initial = g.fingerprint()
        if initial != instance["initial_state_sha256"]:
            raise ValueError("GO state mismatch")
        seal = digest(snapshot) if snapshot else None
        if snapshot and snapshot["task"] != digest(instance):
            raise ValueError("wrong sealed instance")
        if snapshot:
            save(directory / "sealed.json", snapshot)
        fault = None
        checksum = None
        if snapshot and snapshot["bundle"]["manifest.json"]["mode"] == "driver":
            checksum = driver_digest(seal)
        with gzip.open(directory / "race.jsonl.gz", "wt", compresslevel=2) as stream:

            def log(game, a):
                if checksum is not None and a is not None:
                    record_control(checksum, a)
                record = [game.ticks, a, game.row, game.progress.best]
                stream.write(
                    json.dumps(record, separators=(",", ":"), allow_nan=False) + "\n"
                )
                if game.ticks % 250 == 0:
                    stream.flush()

            log(g, None)
            if snapshot:
                try:
                    run(g, snapshot["bundle"], log)
                except (RuntimeStartupError, TimeoutError, ScreenError) as exc:
                    fault = {
                        "phase": "driver_startup"
                        if isinstance(exc, RuntimeStartupError)
                        else "native_screen"
                        if isinstance(exc, ScreenError)
                        else "simulation_watchdog",
                        "type": type(exc).__name__,
                    }
            else:
                g.status = "no_submission"
        reason = (
            "native_terminated"
            if g.success()
            else "step_limit"
            if g.ticks == 18000
            else "agent_finished"
        )
        final = {
            "schema": instance["protocol"],
            "finalized": True,
            "benchmark": "driftline",
            "env_id": instance["env_id"],
            "seed": instance["seed"],
            "instance_sha256": digest(instance),
            "initial_state_sha256": initial,
            "success": g.success(),
            "terminated": g.success(),
            "truncated": False,
            "steps": g.ticks,
            "max_steps": 18000,
            "invalid_actions": int(g.status == "policy_error"),
            "reason": reason,
            "end_source": {
                "native_terminated": "native",
                "step_limit": "budget",
                "agent_finished": "agent",
            }[reason],
            "budget_exhausted": g.ticks == 18000,
            "result_valid": True,
            "error_category": None,
            "error": None,
            "sim_error": 0,
            "elapsed_seconds": time.monotonic() - start,
            "metrics": g.metrics(),
            "video_source": "live",
            "submission_sha256": seal,
        }
        if checksum is not None:
            final["driver_actions_sha256"] = checksum.hexdigest()
        if fault:
            final.update(
                reason="environment_error",
                end_source="environment",
                sim_error=1,
                result_valid=False,
                error_category="environment",
                error=fault,
                success=None,
                metrics=None,
                invalid_actions=0,
            )
        final["return"] = 0.0
        save(directory / "road.json", g.road)
        final["road_sha256"] = digest(g.road)
        final["trajectory_sha256"] = hashlib.sha256(
            (directory / "race.jsonl.gz").read_bytes()
        ).hexdigest()
        save(directory / "final.json", final)
        save(directory / "episode.jsonl", dict(event="final", **final))
        if snapshot and not fault:
            try:
                from replay import export

                export([directory], directory, ["Driver"], g.road)
            except Exception as exc:  # noqa: BLE001 - media failures cannot change the official result
                save(
                    directory / "recording.json",
                    {"video_source": "live", "render_error": str(exc)},
                )
        else:
            save(
                directory / "recording.json",
                {
                    "video_source": "live",
                    "render_error": None,
                    "status": "environment_error" if fault else "not_started",
                },
            )
        return final
    finally:
        g.close()
