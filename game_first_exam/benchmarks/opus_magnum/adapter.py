"""Validate an Opus Magnum solution with the upstream omsim executable."""

import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic

from instance_schema import EXAM_PUZZLES, validate

_RESULT = re.compile(
    r"(?P<cost>\d+)g/(?P<instructions>\d+)i@0 (?P<cycles>\d+)c/(?P<area>\d+)a@V"
)


def _check_layout(executable, workdir, ports, remaining):
    names = ("overlap", "duplicate reagents", "duplicate products",
             "parts of type input", "parts of type out-std", "parts of type out-rep")
    flags = [arg for name in names for arg in ("--metric", name)]
    result = subprocess.run(
        [str(executable.resolve(strict=True)), *flags, "--puzzle-file", "input.puzzle",
         "--", "candidate.solution"],
        cwd=workdir, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=remaining, check=False,
    )
    lines = result.stdout.splitlines()
    if (result.returncode or len(lines) != len(names)
            or any(not re.fullmatch(re.escape(name) + r": [0-9]+", line)
                   for line, name in zip(lines, names))):
        raise RuntimeError(f"omsim layout metrics failed: {result.stdout!r} {result.stderr!r}")
    values = tuple(int(line.rsplit(" ", 1)[1]) for line in lines)
    if values != (0, 0, 0, *ports, 0):
        return "Layout requires zero overlap and exactly one port per input and output ID"


def verify_solution(instance, executable: Path, puzzle: Path, solution: bytes):
    validate(instance)
    digest, inputs, outputs = EXAM_PUZZLES[instance["env_id"]]
    puzzle_bytes = puzzle.read_bytes()
    if hashlib.sha256(puzzle_bytes).hexdigest() != digest:
        raise ValueError("native puzzle does not match its pinned SHA-256")
    if len(solution) > 3072:
        return {"solved": False, "native_error": "solution exceeds 3072 bytes"}

    # Fixed names in a private directory prevent submitted paths from becoming CLI input.
    with TemporaryDirectory(prefix="game-exam-omsim-") as workdir:
        (Path(workdir) / "input.puzzle").write_bytes(puzzle_bytes)
        (Path(workdir) / "candidate.solution").write_bytes(solution)
        started = monotonic()
        result = subprocess.run(
            [str(executable.resolve(strict=True)), "--puzzle-file", "input.puzzle",
             "--", "candidate.solution"],
            cwd=workdir, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=60, check=False,
        )

        if result.returncode == 0:
            error = _check_layout(executable, workdir, (inputs, outputs), 60 - (monotonic() - started))
            if error:
                return {"solved": False, "native_error": error}

    output = result.stdout.strip()
    if result.returncode == 0:
        match = _RESULT.fullmatch(output)
        if match is None:
            raise RuntimeError(f"unexpected omsim result: {output!r}")
        return {"solved": True, **{key: int(value) for key, value in match.groupdict().items()}}
    # Upstream returns -1 for reported parser and simulator errors.
    if result.returncode in (255, -1, 4294967295) and output and not result.stderr.strip():
        if output.startswith(("could not parse puzzle", "invalid puzzle file")):
            raise RuntimeError(f"omsim rejected the trusted puzzle: {output}")
        return {"solved": False, "native_error": output}
    raise RuntimeError(f"omsim exited with {result.returncode}: {result.stderr.strip()}")


class Adapter:
    def __init__(self, instance, assets):
        validate(instance)
        self.instance = instance
        self.path = Path(assets) / "input.puzzle"
        self.puzzle = self.path.read_bytes()
        if hashlib.sha256(self.puzzle).hexdigest() != instance["native"]["puzzle_sha256"]:
            raise ValueError("puzzle digest mismatch")
        self.result = {"solved": False}

    def spec(self):
        from instance_schema import CAPABILITIES
        return {"adapter_version": "1.0.0", "capabilities": dict(CAPABILITIES),
                "action_schema": {"type": "string", "pattern": "[A-Za-z0-9+/=]+", "max_length": 4096},
                "actions": "Standard base64 of the native binary .solution (at most 3072 bytes)."}

    def observe(self):
        return {"puzzle_base64": base64.b64encode(self.puzzle).decode(), "last_result": self.result.copy()}

    def step(self, action):
        from contracts import Transition
        try:
            solution = base64.b64decode(action, validate=True)
        except ValueError:
            self.result = {"solved": False, "native_error": "invalid base64"}
        else:
            try:
                self.result = verify_solution(self.instance, Path("/usr/local/bin/omsim"), self.path, solution)
            except subprocess.TimeoutExpired:
                self.result = {"solved": False, "native_error": "simulation timeout"}
        return Transition(float(self.success()), terminated=self.success())

    def success(self):
        return self.result["solved"]

    def metrics(self):
        solved = int(self.success())
        return {"solved": solved, "completion_score": 100 * solved,
                **{key: self.result.get(key) for key in ("cycles", "cost", "area", "instructions")}}

    def fingerprint(self):
        return hashlib.sha256(json.dumps(self.observe(), sort_keys=True).encode()).hexdigest()

    def frame(self):
        from scoreboard import scoreboard
        return scoreboard("opus_magnum", self)

    def close(self):
        pass
