"""Host checks for the Chess coding client and isolated native verifier."""
import hashlib
import json


def validate_instance(value, schema):
    from config_schema import validate_instance as validate
    return validate(value)


def describe_interface(instance, mode):
    from benchmark_tools.client_exam import describe_interface as describe
    return describe(instance, mode)


def validate_layout(exam, schema, *, images, schema_file):
    from benchmark_tools.client_exam import validate_layout as validate_client_layout
    from game_network import OFFLINE, policy

    if exam.mode != "standard" or exam.agent_instructions != {"by_type": {"coding": "instruction.md"}}:
        raise ValueError(f"{exam.name}: Chess requires the standard coding instruction")
    if exam.config["agent"]["timeout_sec"] != 600:
        raise ValueError(f"{exam.name}: Chess requires a 600-second session")
    if (any(exam.config["agent"].get(k) != v for k, v in policy(exam.path).items())
            or any(exam.config["environment"].get(k) != v for k, v in OFFLINE.items())):
        raise ValueError(f"{exam.name}: Chess requires offline setup and its restricted agent policy")
    return validate_client_layout(exam, schema, images=images, schema_file=schema_file,
                                  client_filename="_game_client.py")


def cutoff_note(bench, name, mode):
    if bench == "Chess v0.2":
        return (
            "The wall-clock budget covers writing, testing, model deliberation and waiting for replies. "
            "The simulator stops accepting decisions at the monitor deadline. A decision accepted before "
            "the deadline can finish. The episode is graded as it stands. Use GameClient's time_left_s "
            "or the deadline in /run/rcb-limits/usage.json."
        )
    return (
        "The wall-clock budget covers writing, testing, model deliberation and waiting for replies. "
        "Use the session deadline in /run/rcb-limits/usage.json. The game service also has a countdown "
        "starting at the first observation or accepted action. The episode is graded at the cutoff."
    )


def _bridge_failure(artifacts):
    audit = artifacts / "run/chess-private/bridge-submit.jsonl"
    if not audit.is_file():
        return "missing_chess_bridge_audit"
    try:
        remaining = set()
        delivered = set()
        for line in audit.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            key = (row["request_id"], row["expected_step"] + 1, row["action"])
            if row["event"] == "transport_error":
                if key not in delivered:
                    remaining.add(key)
            elif row["event"] == "response_available":
                remaining.discard(key)
                delivered.add(key)
            else:
                return "invalid_chess_bridge_audit"
        if not remaining:
            return None
        episode = artifacts / "data/episode.jsonl"
        for line in episode.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            if row.get("event") == "step" and (row["request_id"], row["step"], row["action"]) in remaining:
                return "chess_committed_reply_unavailable"
    except (OSError, ValueError, KeyError, TypeError):
        return "invalid_chess_bridge_audit"
    return None


def report_outcome(artifacts, native, agent_name):
    """Retain the Chess outcome only when the collected native trace agrees."""
    trace = artifacts / "data/chess_plies.jsonl"
    try:
        with trace.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
    except OSError:
        digest = None
    if digest is None or digest != native.get("trace_sha256"):
        return None, ("evidence", "Missing or inconsistent collected native Chess trace")
    if agent_name == "codex":
        try:
            ready = (artifacts / "run/chess-private/codex-state").read_text().strip()
        except OSError:
            ready = None
        if ready != "ready":
            return None, ("infrastructure", "Chess Codex sandbox readiness was not recorded")
    if native.get("setup_plies"):
        if problem := _bridge_failure(artifacts):
            return None, ("infrastructure", problem)
    return native.get("outcome"), None
