"""Validate a frozen author submission. Only the separate arena awards game points."""
import hashlib
import json
from pathlib import Path

from sandbox import SubmissionError


def evaluate(instance, source, output, sandbox):
    data = Path("/data")
    summary = json.loads((data / "summary.json").read_bytes())
    receipts = json.loads((data / "practice-receipts.json").read_bytes())
    if (summary["exam"] != instance["family"] or summary["revision"] != instance["engine_commit"]
            or summary["condition"] != "practice" or summary["matches"]):
        raise ValueError("Incompatible collection")
    if not receipts:
        raise SubmissionError("no_practice")
    bot = (source / "bot.py").read_bytes()
    if not bot.strip() or len(bot) > 262144:
        raise SubmissionError("invalid submission size")
    try:
        compile(bot, "bot.py", "exec")
    except (ValueError, SyntaxError, RecursionError) as error:
        raise SubmissionError("invalid Python") from error
    for i, receipt in enumerate(receipts):
        raw = (data / f"practice-{i:03d}.json").read_bytes()
        game = json.loads(raw)
        if (receipt["exam"] != instance["family"] or receipt["views"] <= 0
                or receipt["native_sha256"] != hashlib.sha256(raw).hexdigest()
                or game.get("failCause") or len(game["views"]) != receipt["views"]
                or [game["scores"][str(j)] for j in range(len(game["scores"]))] != receipt["scores"]):
            raise ValueError("Invalid native practice evidence")
    return dict(submission_ready=1, success=True, steps=len(receipts),
                sealed_ns=summary["sealed_ns"],
                receipts_sha256=hashlib.sha256((data / "practice-receipts.json").read_bytes()).hexdigest())
