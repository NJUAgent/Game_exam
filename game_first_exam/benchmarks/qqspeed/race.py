"""Trusted one-shot execution. Scoring and playback never evaluate submitted code."""

import gzip
import hashlib
import json
import time
from pathlib import Path

from adapter import Adapter, digest
from program import SandboxStartupError, run


def save(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, allow_nan=False, separators=(",", ":")) + "\n")
    temp.replace(path)


def official(instance, directory, snapshot, practice_renderer=None):
    directory = Path(directory)
    (directory / "started").touch(exist_ok=False)
    start = time.monotonic()
    g = Adapter(instance)
    try:
        if practice_renderer is not None and g.renderer != practice_renderer:
            raise RuntimeError("renderer changed after practice")
        initial = g.fingerprint()
        if initial != instance["initial_state_sha256"]:
            raise ValueError("GO state mismatch")
        seal = digest(snapshot) if snapshot else None
        if snapshot and snapshot["task"] != digest(instance):
            raise ValueError("wrong sealed instance")
        if snapshot:
            save(directory / "sealed.json", snapshot)
        fault = None
        with gzip.open(directory / "race.jsonl.gz", "wt", compresslevel=2) as stream:

            def log(game, a):
                record = [game.ticks, a, game.row]
                stream.write(
                    json.dumps(record, separators=(",", ":"), allow_nan=False) + "\n"
                )
                if game.ticks % 250 == 0:
                    stream.flush()

            log(g, None)
            if snapshot:
                try:
                    run(g, snapshot["bundle"], log)
                except SandboxStartupError as exc:
                    fault = {"stage": "sandbox_startup", "message": str(exc)}
            else:
                g.status = "no_submission"
        reason = (
            "native_terminated"
            if g.success()
            else "step_limit"
            if g.ticks == 18181
            else "agent_finished"
        )
        final = dict(
            schema=instance["protocol"],
            finalized=True,
            benchmark="qqspeed",
            env_id=instance["env_id"],
            seed=instance["seed"],
            instance_sha256=digest(instance),
            initial_state_sha256=initial,
            success=g.success(),
            terminated=g.success(),
            truncated=False,
            steps=g.ticks,
            max_steps=18181,
            invalid_actions=int(g.status == "policy_error"),
            reason=reason,
            end_source={
                "native_terminated": "native",
                "step_limit": "budget",
                "agent_finished": "agent",
            }[reason],
            budget_exhausted=g.ticks == 18181,
            result_valid=True,
            error_category=None,
            error=None,
            sim_error=0,
            elapsed_seconds=time.monotonic() - start,
            metrics=g.metrics(),
            timing=g.timing(),
            practice_renderer=practice_renderer or g.renderer,
            video_source="live",
            submission_sha256=seal,
        )
        if fault:
            final.update(
                success=None, metrics=None, result_valid=False, sim_error=1,
                reason="environment_error", end_source="environment",
                error_category="environment", error=fault,
            )
        final["return"] = 0.0
        save(directory / "road.json", g.road)
        final["road_sha256"] = digest(g.road)
        final["trajectory_sha256"] = hashlib.sha256(
            (directory / "race.jsonl.gz").read_bytes()
        ).hexdigest()
        save(directory / "final.json", final)
        save(directory / "episode.jsonl", dict(event="final", **final))
        if fault:
            save(directory / "recording.json", dict(status="environment_error", error=fault))
        elif snapshot:
            try:
                from replay import export

                export(directory)
            except Exception as exc:
                save(
                    directory / "recording.json",
                    dict(video_source="live", render_error=str(exc)),
                )
        else:
            save(
                directory / "recording.json",
                dict(video_source="live", render_error=None, status="not_started"),
            )
        return final
    finally:
        g.close()
