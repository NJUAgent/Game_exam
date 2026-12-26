"""Run one unmodified Conquest tournament round with two fresh QuickJS workers."""
import gzip
import hashlib
import os
from pathlib import Path
import signal
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
LIMIT = 256 * 1024
SEATS = ("PLR1", "PLR2")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def check_source(raw):
    if not raw.strip() or len(raw) > LIMIT or "\x00" in raw.decode("utf-8"):
        raise ValueError("expected nonempty UTF-8 source up to 256 KiB")
    return raw


def duel(sources, seed, replay, timeout=30):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / "worker.cjs").symlink_to(ROOT / "native/worker.cjs")
        for seat, raw in zip(SEATS, sources, strict=True):
            (path / (seat + ".js")).write_bytes(check_source(raw))
        cmd = ["java", "-Xmx128m", "-Djava.awt.headless=true", "-cp",
               os.environ.get("CONQUEST_CLASSES", str(ROOT / "classes")), "Match", str(seed)]
        with subprocess.Popen(cmd, cwd=path, start_new_session=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as proc:
            try:
                log, _ = proc.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.communicate()
                raise
        if proc.returncode:
            raise RuntimeError("native engine failed")
        verdict, = [s[8:] for s in log.decode().splitlines() if s.startswith("VERDICT ")]
        winner, *counts = verdict.split(";")
        regions1, armies1, regions2, armies2, rounds = map(int, counts)
        raw = (path / "match.log").read_bytes()
        lines = raw.decode().splitlines()
        original = lines[lines.index("---// GAME ENDED //---") + 1].split(";")
        if (original[1:] != counts or winner not in (*SEATS, "NONE") or not 1 <= rounds <= 100
                or lines[0].split(";")[9:] != [str(seed), "true", "10000", "5", "100", "CONTINUAL_1_1_A60_D70"]):
            raise RuntimeError("mismatched native record")
        faults = {}
        for seat in SEATS:
            expected = 1 + 2 * rounds
            if (int((path / (seat + ".count")).read_text()) != expected
                    or sum(s.startswith(seat + "|<--|") for s in lines) != expected):
                raise RuntimeError("incomplete native responses")
            error = path / (seat + ".fault")
            if error.exists():
                faults[seat] = error.read_text()
        if faults:
            reason = "double_forfeit" if len(faults) == 2 else "forfeit"
            result = next((s for s in SEATS if s not in faults), "NONE")
        else:
            result = winner
            reason = ("elimination" if original[0] != "NONE" else "regions" if regions1 != regions2
                      else "armies" if armies1 != armies2 else "draw")
        packed = gzip.compress(raw, mtime=0)
        replay.write_bytes(packed)
        return dict(seed=seed, hashes=list(map(digest, sources)), raw_winner=original[0],
                    tournament_winner=winner, winner=result, reason=reason, faults=faults,
                    rounds=rounds, regions=[regions1, regions2], armies=[armies1, armies2],
                    replay=replay.name, replay_sha256=digest(packed))
