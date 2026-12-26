"""Independent eligibility check. Only the paired native series awards game points."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from sandbox import SubmissionError, limits


def evaluate(instance, source, output, sandbox):
    # The general single-file compiler cannot link the native SDK translation unit.
    uid = 60000
    sandbox.uids.add(uid)
    build = Path(tempfile.mkdtemp(prefix="tank-build-", dir=sandbox.root))
    cpp = build / "bot.cpp"
    shutil.copyfile(source / "bot.cpp", cpp)
    os.chown(cpp, uid, uid)
    os.chown(build, uid, uid)
    try:
        result = subprocess.run(
            ["g++", "-std=c++20", "-O2", "-static", "-pthread", "-I/workspace",
             "bot.cpp", "/workspace/tank_main.cpp", "-o", "bot"],
            cwd=build, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=100, env={"PATH": "/usr/bin:/bin"},
            preexec_fn=lambda: limits(uid, compiling=True),
        )
    except subprocess.TimeoutExpired as exc:
        raise SubmissionError("compilation timed out") from exc
    if result.returncode < 0:
        raise RuntimeError("compiler terminated unexpectedly")
    if result.returncode:
        raise SubmissionError("submission failed to build with the native SDK")
    return {"success": True, "buildable": 1, "submission_valid": True, "steps": 0}
