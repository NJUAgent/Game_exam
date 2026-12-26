"""Independent consistency checks over trusted sim evidence."""

import gzip
import hashlib
import json
from pathlib import Path

GATES = {
    "crossover": [158540, 341372, 535372, 631058, 837886],
    "showcase": [112124, 339204, 482743, 674159, 904159, 1049823, 1305442, 1522566],
}


ZERO = [0, 0, 0, False, False]


def action(value):
    if (
        not isinstance(value, list)
        or len(value) != 5
        or any(
            type(x) not in (int, float) or not (-int(i == 2) <= x <= 1)
            for i, x in enumerate(value[:3])
        )
        or any(type(x) is not bool for x in value[3:])
    ):
        raise ValueError("expected [throttle,brake,steer,handbrake,respawn]")
    return value


def validate(bundle):
    if not isinstance(bundle, dict) or set(bundle) - {
        "manifest.json",
        "driver.js",
        "params.json",
        "actions.json",
    }:
        raise ValueError("files")
    if (
        not isinstance(bundle.get("manifest.json"), dict)
        or type(bundle["manifest.json"].get("version")) is not int
    ):
        raise ValueError("manifest")
    mode = bundle["manifest.json"].get("mode")
    if mode not in ("actions", "driver") or bundle["manifest.json"] != {
        "mode": mode,
        "version": 1,
    }:
        raise ValueError("manifest")
    if not isinstance(bundle.get("params.json", {}), dict):
        raise ValueError("params")  # noqa: TRY004 - all malformed bundles use ValueError
    if mode == "actions" or "actions.json" in bundle:
        actions = bundle.get("actions.json")
        if not isinstance(actions, list) or not 1 <= len(actions) <= 18000:
            raise ValueError("sequence length")
        for a in actions:
            action(a)
    if mode == "driver" or "driver.js" in bundle:
        source = bundle.get("driver.js")
        if not isinstance(source, str) or not 1 <= len(source.encode()) <= 262144:
            raise ValueError("driver")
    return mode


def driver_digest(seal):
    # Commit to the exact dynamic control stream under this particular submission.
    return hashlib.sha256(b"driftline-driver-v1\n" + bytes.fromhex(seal))


def record_control(checksum, control):
    checksum.update(
        json.dumps(control, allow_nan=False, separators=(",", ":")).encode() + b"\n"
    )


def validate_metrics(final, instance):
    m = final["metrics"]
    ticks, done = final["steps"], final["success"]
    bounds = GATES[instance["family"]]
    best, k = m["best_mm"], m["passed"]
    if (
        type(k) != int
        or not 0 <= k < len(bounds)
        or type(best) != int
        or len(m["splits_ms"]) != k
    ):
        raise ValueError("invalid route evidence")
    state = m["end_reason"]
    if state not in ("finished", "timeout", "no_submission", "policy_error"):
        raise ValueError("status")
    if (
        m["race_ticks"] != ticks
        or done != m["finished"]
        or done != final["terminated"]
        or done != (state == "finished")
        or (not done and ticks == 18000) != (state == "timeout")
        or m["elapsed_ms"] != (ticks * 10 if done else None)
        or m["length_mm"] != bounds[-1]
        or m["progress"] != best / bounds[-1]
        or final["return"] != 0
        or type(m["rank_time_ms"]) is not int
        or m["rank_time_ms"] != (ticks * 10 if done else 180000)
        or type(m["progress"]) is not float
        or type(m["finished"]) is not bool
        or (done and ticks == 0)
        or (done and (best != bounds[-1] or k != len(bounds) - 1))
        or (not done and not (bounds[k - 1] if k else 0) <= best < bounds[k])
        or (state == "no_submission") != (final["submission_sha256"] is None)
        or (state == "no_submission" and (ticks or k or best))
    ):
        raise ValueError("inconsistent lap result")


def verify(folder, final, instance=None):
    road = json.loads((folder / "road.json").read_text())
    if (
        hashlib.sha256(
            json.dumps(road, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        != final["road_sha256"]
    ):
        raise ValueError("wrong course evidence")
    raw = (folder / "race.jsonl.gz").read_bytes()
    if hashlib.sha256(raw).hexdigest() != final["trajectory_sha256"]:
        raise ValueError("corrupt trace")
    sequence = checksum = None
    if final["submission_sha256"] is not None:
        sealed = json.loads((folder / "sealed.json").read_text())
        data = json.dumps(
            sealed, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()
        if (
            hashlib.sha256(data).hexdigest() != final["submission_sha256"]
            or sealed["task"] != final["instance_sha256"]
        ):
            raise ValueError("submission mismatch")
        bundle = sealed["bundle"]
        if validate(bundle) == "actions":
            sequence = bundle["actions.json"]
        else:
            checksum = driver_digest(final["submission_sha256"])
    # Independently project the trusted positions. A monotone counter alone
    # cannot distinguish earned distance from a forged high-water mark.
    from progress import Progress

    projection = Progress(road)
    splits = []
    best = respawns = n = 0
    with gzip.open(folder / "race.jsonl.gz", "rt") as stream:
        for line in stream:
            i, control, row, p = json.loads(line)
            if type(i) is not int or i != n:
                raise ValueError("trace order")
            if i == 0:
                if control is not None:
                    raise ValueError("initial action must be null")
            else:
                action(control)
                if sequence is not None:
                    expected = sequence[i - 1] if i <= len(sequence) else ZERO
                    if control != expected:
                        raise ValueError("action differs from sealed sequence")
                elif checksum is not None:
                    record_control(checksum, control)
                else:
                    raise ValueError("action without submission")
            if i:
                projection.update(row)
            if type(p) is not int or projection.best != p:
                raise ValueError("progress differs from recorded native positions")
            if (
                row["state"]["tick"] != 300 + i
                or p < best
                or (
                    row["ms"] is not None
                    and (i != final["steps"] or not final["success"])
                )
            ):
                raise ValueError("trace order")
            if row["passed"] != len(splits):
                splits.append(i * 10)
                if row["passed"] != len(splits):
                    raise ValueError("checkpoint order")
            respawns += int(row["respawn"])
            best = p
            n += 1
    if checksum is not None and checksum.hexdigest() != final.get(
        "driver_actions_sha256"
    ):
        raise ValueError("driver actions mismatch")
    if n != final["steps"] + 1:
        raise ValueError("incomplete trace")
    if final.get("reason") == "environment_error":
        return  # No native metrics on infrastructure failures. grade() checks the fault.
    m = final["metrics"]
    if (
        m["splits_ms"] != splits
        or m["respawns"] != respawns
        or m["best_mm"] != best
        or row["ms"] != m["elapsed_ms"]
        or row["medal"] != m["medal"]
    ):
        raise ValueError("incomplete trace")


if __name__ == "__main__":
    p = Path("/data")
    final = json.loads((p / "final.json").read_text())
    verify(p, final, json.loads(Path("/tests/instance.json").read_text()))
