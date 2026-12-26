"""Rank by completion and elapsed race ticks. Native opponent place is diagnostic only."""

import gzip, hashlib, json, math
from pathlib import Path


def hardware(name):
    return (isinstance(name, str) and "NVIDIA" in name and "Vulkan" in name
            and not any(x in name.lower() for x in ("swiftshader", "llvmpipe", "software")))


def terminal_status(finished, grace_expired, ticks, max_steps):
    """The native finish and grace signals take precedence over the input budget."""
    if finished:
        return "finished"
    if grace_expired:
        return "grace_expired"
    return "timeout" if ticks == max_steps else "running"


def solo_score(finished, race_ticks, progress):
    """Leave a strict gap even for a finish on the last allowed tick."""
    return 100 - race_ticks / 1800 if finished else 40 * progress


def metrics(status, ticks, row, length, laps, resets):
    done = status == "finished"
    n = max(0, ticks - 181)
    p = (
        1.0
        if done
        else max(0, min(999999, math.floor(row[11] / (2 * length) * 1e6))) / 1e6
    )
    place = None if status == "no_submission" else row[36].index(3) + 1
    score = solo_score(done, n, p)
    return dict(
        place=place,
        # Keep the native accumulated clock. Reconstructing it as ticks/60 can
        # change the upstream >= 10 comparison by a frame at the boundary.
        race_clock_s=row[29],
        first_finish_s=None if row[37] < 0 else row[37],
        end_reason=status,
        finished=done,
        race_ticks=n,
        finish_time_s=n / 60 if done else None,
        progress=p,
        lap_ticks=laps,
        resets=resets,
        race_score=score,
    )


def validate_metrics(final, instance):
    m = final["metrics"]
    ok = final["success"]
    n = max(0, final["steps"] - 181)
    p = m["progress"]
    place = m["place"]
    state = m["end_reason"]
    clock, first = m["race_clock_s"], m["first_finish_s"]
    if (type(clock) not in (float, int) or not math.isfinite(clock)
            or abs(clock - n / 60) > 1e-7
            or first is not None and (type(first) not in (float, int) or not 0 <= first <= clock)):
        raise ValueError("inconsistent race clock")
    grace = first is not None and clock - first >= 10
    expected = terminal_status(ok, grace, final["steps"], instance["max_steps"])
    if expected == "running":
        expected = "no_submission" if final["submission_sha256"] is None else "policy_error"
    if (
        state
        not in ("finished", "grace_expired", "timeout", "no_submission", "policy_error")
        or (
            place is not None
            if state == "no_submission"
            else (type(place) != int or not 1 <= place <= 6)
        )
        or not 0 <= p <= 1
        or ok != (state == "finished")
        or ok != final["terminated"]
        or ok != (p == 1)
        or n != m["race_ticks"]
        or type(final["steps"]) is not int
        or not 0 <= final["steps"] <= 18181
        or (ok and n <= 0)
        or state != expected
        or m["finished"] != ok
        or final["invalid_actions"] != int(state == "policy_error")
        or (state == "no_submission") != (final["submission_sha256"] is None)
        or (state == "no_submission" and final["steps"])
        or m["finish_time_s"] != (n / 60 if ok else None)
        or m["race_score"] != solo_score(ok, n, p)
        or final["return"] != 0
    ):
        raise ValueError("inconsistent race result")


def digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    ).hexdigest()


def verify(folder, final, instance):
    if final.get("reason") == "environment_error":
        # The shared grader checks the environment_error schema and emits no score.
        if (final.get("result_valid") is not False or final.get("metrics") is not None
                or final.get("steps") != 0 or final.get("invalid_actions") != 0
                or final.get("error", {}).get("stage") != "sandbox_startup"):
            raise ValueError("inconsistent trusted startup failure")
        return
    validate_metrics(final, instance)
    timing = final["timing"]
    if not hardware(timing["renderer"]) or timing["renderer"] != final["practice_renderer"]:
        raise ValueError("GPU renderer mismatch")
    if any(not math.isfinite(timing[k]) or timing[k] < 0
           for k in ("render_s", "advance_s", "driver_s", "views")):
        raise ValueError("invalid timing")
    road = json.loads((folder / "road.json").read_text())
    trace = folder / "race.jsonl.gz"
    if (
        digest(road) != final["road_sha256"]
        or road["map"] != instance["family"]
        or road["html"] != instance["html_sha256"]
        or hashlib.sha256(trace.read_bytes()).hexdigest() != final["trajectory_sha256"]
    ):
        raise ValueError("wrong track or trace")
    if final["submission_sha256"]:
        sealed = json.loads((folder / "sealed.json").read_text())
        if digest(sealed) != final["submission_sha256"] or sealed["task"] != digest(
            instance
        ):
            raise ValueError("wrong submission")
    laps = []
    resets = 0
    last = -1
    prev = 0
    length = road["length"]
    with gzip.open(trace, "rt") as f:
        for count, line in enumerate(f):
            i, a, row = json.loads(line)
            if (
                i != count
                or i > final["steps"]
                or len(row) != 39
                or len(row[35]) != 5
                or sorted(row[36]) != list(range(6))
                or abs(row[29] - max(0, i - 181) / 60) > 1e-7
                or abs(row[11] - row[8] * length - row[6]) > 1e-6
                or (i and (type(a) != int or not 0 <= a <= 255))
                or (
                    i == 0
                    and (
                        a is not None
                        or digest([road, 0, row]) != instance["initial_state_sha256"]
                    )
                )
            ):
                raise ValueError("invalid frame")
            if i:
                if row[30] != bool(i > 181 and a & 128 and not prev & 128):
                    raise ValueError("reset")
                prev = a
                cars = [
                    (row[12], row[29], row[11]) if j == 3 else None for j in range(6)
                ]
                for j, r in zip([0, 1, 2, 4, 5], row[35], strict=True):
                    cars[j] = (r[7], r[8], r[6])
                order = sorted(
                    range(6),
                    key=lambda j: (
                        not cars[j][0],
                        cars[j][1] if cars[j][0] else -cars[j][2],
                    ),
                )
                if order != row[36] or (row[12] or row[38]) and i != final["steps"]:
                    raise ValueError("rank or early terminal")
            if row[8] > max(last, 0):
                laps.append(i - 181)
            last = row[8]
            resets += int(row[30])
    state = final["metrics"]["end_reason"]
    if (
        i != final["steps"]
        or row[12] != final["success"]
        or (not row[12] and row[38] != (row[37] >= 0 and row[29] - row[37] >= 10))
        or terminal_status(row[12], row[38], i, instance["max_steps"])
        != ("running" if state in ("policy_error", "no_submission") else state)
        or metrics(state, i, row, length, laps, resets) != final["metrics"]
    ):
        raise ValueError("terminal evidence mismatch")


if __name__ == "__main__":
    root = Path("/data")
    try:
        verify(
            root,
            json.loads((root / "final.json").read_text()),
            json.loads(Path("/tests/instance.json").read_text()),
        )
    except Exception as exc:
        out = Path("/logs/verifier")
        (out / "metrics.json").write_text(
            json.dumps(
                dict(
                    success=0,
                    infra_error=1,
                    result_valid=False,
                    error_category="evidence",
                    error=str(exc),
                )
            )
        )
        (out / "reward.json").write_text(
            '{"success":0,"infra_error":1,"result_valid":0}'
        )
        raise
