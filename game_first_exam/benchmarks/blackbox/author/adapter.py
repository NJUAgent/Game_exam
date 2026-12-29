"""Validate syntax only. The common submission grader hashes the sealed file."""
from sandbox import SubmissionError


def evaluate(instance, source, output, sandbox):
    try:
        compile((source / "controller.py").read_bytes(), "controller.py", "exec")
    except (SyntaxError, ValueError, RecursionError, OverflowError) as exc:
        raise SubmissionError("invalid Python controller") from exc
    return {"submission_valid": 1, "success": True, "steps": 0}
