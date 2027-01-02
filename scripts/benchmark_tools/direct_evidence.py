"""Read-only validation of direct actions, delivered views and optional recordings."""
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

DIRECT = {"agents.direct.agent:DirectModelAgent", "collab_direct:PairedDirect"}
SPECIAL = {"collab_overcooked", "openttd_bench", "openra_rl"}


def _digest(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing regular evidence file")
    h = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def evidence_digest(directory):
    """Bind the collected log, ATIF and each referenced image to the Harbor context."""
    names = ["direct.jsonl", "trajectory.json"]
    log = directory / names[0]
    if log.is_symlink() or log.stat().st_size > 128 * 1024 * 1024:
        raise ValueError("Invalid direct log")
    with log.open("rb") as stream:
        for line in stream:
            item = json.loads(line)
            if item["event"] == "decision" and item.get("image") is not None:
                name = f"screens/{item['step']:06d}.png"
                if item["image"] != name or (directory / "screens").is_symlink():
                    raise ValueError("Unbound screenshot")
                names.append(name)
    result = sha256()
    for name in names:
        result.update(name.encode() + b"\0" + bytes.fromhex(_digest(directory / name)))
    return result.hexdigest()


def recording_status(trial):
    """Check the container structure, independent of the native score. No decoder required."""
    for folder in ("artifacts/data", "verifier"):
        path = trial / folder / "replay.mp4"
        if not path.is_file():
            continue
        try:
            size = path.stat().st_size
            boxes = set()
            with path.open("rb") as stream:
                while stream.tell() < size:
                    pos = stream.tell()
                    head = stream.read(8)
                    length = int.from_bytes(head[:4], "big")
                    if length == 1:
                        length = int.from_bytes(stream.read(8), "big")
                    elif not length:
                        length = size - pos
                    if len(head) != 8 or length < stream.tell() - pos or pos + length > size:
                        return {"status": "invalid"}
                    if length > stream.tell() - pos:
                        boxes.add(head[4:])
                    stream.seek(pos + length)
            if {b"ftyp", b"moov", b"mdat"} <= boxes:
                return {"status": "container_ok", "sha256": _digest(path)}
        except (OSError, ValueError, OverflowError):
            pass
        return {"status": "invalid"}
    return {"status": "missing"}


def _check_seat(directory, meta, benchmark, expected, mode, profile, model, trial):
    summary = meta["direct"]
    if (directory.is_symlink() or meta.get("trajectory_complete") is not True
            or summary.get("trajectory_complete") is not True
            or meta.get("direct_evidence_sha256") != evidence_digest(directory)):
        raise ValueError("Missing or changed controller evidence")
    accepted = []
    requests = set()
    last_turn = last_match = 0
    pending = None
    ended = False
    fixture = False
    with (directory / "direct.jsonl").open("rb") as stream:
        start = json.loads(next(stream))
        if start["event"] != "start":
            raise ValueError("Missing direct start")
        for field, value in dict(input_mode=mode, profile=profile, model_name=model, controller_sha256=expected).items():
            if start[field] != value or summary[field] != value:
                raise ValueError("Wrong controller, model or view")
        if benchmark == "factorio":
            for field, bound in (("max_decisions", 64), ("max_tokens", 4096), ("timeout", 120)):
                if start[field] != summary[field] or not 0 < start[field] <= bound:
                    raise ValueError("Bad FLE model budget")
        for line in stream:
            row = json.loads(line)
            event = row["event"]
            if ended:
                raise ValueError("Trailing events")
            if event == "decision":
                if (pending or not row["request_id"] or row["request_id"] in requests
                        or row["step"] != len(accepted)
                        or (row["image"] is not None) != (mode == "image")):
                    raise ValueError("Decision sequence differs")
                if benchmark == "factorio":
                    from game_first_exam.benchmarks.factorio.direct_player import program
                    prompt = json.loads(row["prompt"])
                    if (mode != "text" or len(requests) >= 64 or prompt["step"] != len(accepted)
                            or prompt["steps_remaining"] != 64 - len(accepted)
                            or prompt["decisions_remaining"] != 64 - len(requests)
                            or row["request_id"] != f"decision-{len(requests) + 1}"):
                        raise ValueError("Invalid FLE decision budget or order")
                    code = program(row["text"]) if row["finish_reason"] == "stop" else None
                    if row["action"] != (sha256(code.encode()).hexdigest() if code else None):
                        raise ValueError("FLE action differs from the model reply")
                requests.add(row["request_id"])
                pending = row
                # A provider may return a dated deployment for a locked model alias.
                base = model.split("/", 1)[-1]
                actual = row["model"].removeprefix(model.split("/", 1)[0] + "/")
                if actual != base and not re.fullmatch(re.escape(base) + r"-\d{4}-\d{2}-\d{2}", actual):
                    fixture = True
            elif event in ("accepted", "rejected"):
                rejected_block = benchmark == "factorio" and event == "rejected"
                if (not pending or pending["request_id"] != row["request_id"]
                        or (not pending["action"] and not rejected_block)
                        or row["step"] != len(accepted) + int(event == "accepted")):
                    raise ValueError("Unmatched receipt")
                if benchmark == "openra_rl":
                    if row["turn"] <= last_turn or row["match"] < last_match or row["match"] <= 0:
                        raise ValueError("Stale callback")
                    last_turn, last_match = row["turn"], row["match"]
                if event == "accepted":
                    rid = f"fle-{len(accepted) + 1}" if benchmark == "factorio" else row["request_id"]
                    accepted.append((rid, pending["action"]))
                elif benchmark not in ("openra_rl", "factorio"):
                    raise ValueError("Unexpected callback")
                pending = None
            elif event == "end" and row["step"] == len(accepted):
                if benchmark == "factorio":
                    stop = row["reason"]
                    if (stop != summary["reason"] or len(requests) != summary["model_calls"]
                            or stop not in {"time_limit", "agent_finished", "step_limit", "decision_limit", "model_error"}
                            or (stop == "decision_limit" and len(requests) != 64)
                            or (stop == "step_limit" and len(accepted) != 64)
                            or (stop == "agent_finished" and (not pending or pending["text"].strip() != "FINISH"
                                                             or pending["finish_reason"] != "stop"))
                            or (pending and stop not in {"time_limit", "agent_finished"})):
                        raise ValueError("Inconsistent FLE decision or finish")
                elif pending and row["reason"] not in ("invalid_action", "time_limit"):
                    raise ValueError("Missing receipt")
                ended = True
            else:
                raise ValueError("Unexpected event")
    if not ended or len(accepted) != summary["accepted_actions"]:
        raise ValueError("Missing final controller event")
    if benchmark not in SPECIAL:
        # Company commands, joint actions and match callbacks have their own native units.
        native = []
        with (trial / "artifacts/data/episode.jsonl").open("rb") as stream:
            for line in stream:
                event = json.loads(line)
                if event["event"] == "settlement":
                    break
                if event["event"] == "step":
                    native.append((event["request_id"], event["action"]))
        if (benchmark == "factorio" and pending and summary["reason"] == "time_limit"
                and len(native) == len(accepted) + 1):
            # Only an exact last action confirmed by the sealed engine may
            # outlive its client. A pending model call alone earns no step.
            final = json.loads((trial / "artifacts/data/final.json").read_bytes())
            if final["reason"] not in {"time_limit", "step_limit"} or not pending["action"]:
                raise ValueError("Unconfirmed late FLE receipt")
            accepted.append((f"fle-{len(native)}", pending["action"]))
        if native != accepted:
            raise ValueError("Controller actions differ from the sealed episode")
    # A valid service failure can close the episode before any model call.
    # The trace remains auditable, but there is no response to attribute.
    return fixture or not requests


def inspect_trial(trial, result, benchmark):
    from game_registry import get_benchmark_dir
    from game_instructions import SELECTION, simulator_view
    from task_conventions import task_toml
    agent = (result.get("config") or {}).get("agent") or {}
    if not benchmark or not (get_benchmark_dir(benchmark) / "direct_player.py").is_file():
        return {}  # Existing enum controllers use their own record format.
    try:
        lock_path = trial / "lock.json"
        if not lock_path.is_file() and agent.get("import_path") not in DIRECT:
            return {}
        lock = json.loads(lock_path.read_bytes())
        if lock.get("agent", {}).get("import_path") not in DIRECT and agent.get("import_path") not in DIRECT:
            return {}
        from benchmark_tools.direct_binding import executed_as
        if not executed_as(lock["agent"], result.get("agent_info") or {}):
            raise ValueError("Wrong executed model")
        task = Path(lock["task"]["path"])
        selection = task_toml(task)["metadata"][SELECTION]
        mode = lock["agent"]["kwargs"]["input_mode"]
        model = lock["agent"]["model_name"]
        kind = "direct_vlm" if mode == "image" else "direct_llm"
        if (mode not in ("text", "image") or selection["agent_type"] != kind or selection["agent_id"] != agent["import_path"]
                or mode != agent["kwargs"]["input_mode"] or model != agent["model_name"]):
            raise ValueError("Wrong controller identity")
        instance = json.loads((task / "tests/instance.json").read_bytes())
        profile = simulator_view(benchmark, selection) or instance["observation_profile"]
        meta = result["agent_result"]["metadata"]
        from agents.direct.agent import bundle
        with TemporaryDirectory() as tmp:
            expected = bundle(Path(tmp), benchmark, mode)
        logs = trial / "agent"
        roles = ("chef", "assistant") if benchmark == "collab_overcooked" else ("",)
        fixture = False
        for role in roles:
            seat = meta["seats"][role] if role else meta
            fixture |= _check_seat(logs / role, seat, benchmark, expected, mode, profile, model, trial)
        return {"direct_execution": "unverified_model" if fixture else "verified",
                "delivered_profile": profile, "controller_sha256": expected}
    except (OSError, TypeError, ValueError, KeyError, AttributeError, OverflowError, StopIteration):
        return {"direct_execution": "invalid_evidence"}
