"""Separate verifier. Only the confined worker loads the frozen agent program."""
import hashlib
import json
import os
from pathlib import Path
import selectors
import shutil
import stat
import subprocess
import sys
import time

from adapter import Adapter, command, public_config, ROOT
from metric_rules import RACES, score

ENTRY = Path("/opt/runner/entry")
OUT = Path("/logs/verifier")


class ProgramError(Exception):
    pass


def freeze(source, dest):
    if source.is_symlink() or not source.is_dir() or not (source / "controller.py").is_file():
        return None
    files = {}
    for p in sorted(source.rglob("*")):
        if p.is_symlink():
            return None
        if p.is_dir():
            continue
        if not stat.S_ISREG(p.stat().st_mode):
            return None
        name = p.relative_to(source)
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, target)
        target.chmod(0o444)
        with target.open("rb") as stream:
            files[str(name)] = hashlib.file_digest(stream, "sha256").hexdigest()
    return files


def seeds():
    # The host supplies the same random key for all entries in a competition.
    # No fallback to public seeds for official results.
    key = bytes.fromhex(os.environ.pop("LSY_PANEL_KEY", ""))
    if len(key) != 32:
        raise ValueError("set a 32-byte hexadecimal LSY_PANEL_KEY on the verifier host")
    values = [int.from_bytes(hashlib.sha256(key + bytes([i])).digest()[:4], "big")
              % (2**31 - 1) + 1 for i in range(RACES)]
    if len(set(values)) != RACES:
        raise ValueError("duplicate race seeds")
    return values


class Channel:
    def __init__(self, child):
        self.child = child
        self.pending = b""
        self.remaining = 20.0

    def request(self, message=None, timeout=2):
        start = time.monotonic()
        deadline = start + (timeout if message is None else min(timeout, self.remaining))
        if message is not None:
            data = json.dumps(message, allow_nan=False).encode() + b"\n"
            if len(data) > 4096:
                raise RuntimeError("oversized observation")
            try:
                if os.write(self.child.stdin.fileno(), data) != len(data):
                    raise ProgramError
            except (BrokenPipeError, BlockingIOError) as exc:
                raise ProgramError from exc
        with selectors.DefaultSelector() as poll:
            poll.register(self.child.stdout, selectors.EVENT_READ)
            while b"\n" not in self.pending:
                if not poll.select(max(0, deadline - time.monotonic())):
                    raise TimeoutError
                data = os.read(self.child.stdout.fileno(), 4097)
                if not data or len(data) + len(self.pending) > 4096:
                    raise ProgramError
                self.pending += data
        if message is not None:
            now = time.monotonic()
            if now > deadline:
                raise TimeoutError
            self.remaining -= now - start
        line, self.pending = self.pending.split(b"\n", 1)
        try:
            return json.loads(line)
        except (ValueError, RecursionError) as exc:
            raise ProgramError from exc


def cpu(pid):
    # CPU time of the isolated, single-threaded child, excluding IPC waits and simulation.
    raw = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    return (int(raw[11]) + int(raw[12])) / os.sysconf("SC_CLK_TCK")


def race(game, index, recorder):
    t = tr = stopped = False
    env = dict(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", LC_ALL="C.UTF-8")
    with subprocess.Popen([sys.executable, "-I", "-B", str(ROOT / "worker.py")],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, env=env, cwd="/") as child:
        os.set_blocking(child.stdin.fileno(), False)
        ch = Channel(child)
        try:
            # Readiness precedes all agent imports. Failure here invalidates the run.
            try:
                if ch.request(timeout=15) != "ready":
                    raise RuntimeError("sandbox not ready")
            except (ProgramError, TimeoutError) as exc:
                raise RuntimeError("sandbox startup failed") from exc
            status = "controller_error"
            obs = game.observe()
            recorder.event(dict(race=index, step=0, obs=obs))
            if ch.request(dict(op="start", obs=obs, config=public_config()), 5) != "loaded":
                raise ProgramError
            start_cpu = cpu(child.pid)
            while True:
                values = ch.request(dict(op="action", obs=obs))
                try:
                    action = command(values)
                except (ValueError, TypeError) as exc:
                    raise ProgramError from exc
                step = game.step(json.dumps(action.tolist()))
                t, tr = step.terminated, step.truncated
                obs = game.observe()
                recorder.event(dict(race=index, step=game.steps, action=action.tolist(), obs=obs,
                                    reward=step.reward, terminated=t, truncated=tr))
                stopped = ch.request(dict(op="feedback", obs=obs, reward=step.reward,
                                          terminated=t, truncated=tr))
                if type(stopped) is not bool:
                    raise ProgramError
                if cpu(child.pid) - start_cpu > 10:
                    raise TimeoutError
                if stopped or t or tr:
                    break
            if ch.request(dict(op="end")) != "done":
                raise ProgramError
            status = "finished" if game.success() else "dnf"
        except ProgramError:
            status = "controller_error"
            stopped = False
        except TimeoutError:
            status = "timeout"
        finally:
            child.kill()
    return dict(race=index, status=status, **game.metrics(), terminated=t, truncated=tr,
                stopped=stopped, trajectory_sha256=game.fingerprint(),
                time_s=(game.steps - 1) / 50 if status == "finished" else None)


def grade():
    from recording import Recorder
    from replay import render_video

    instance = (ROOT / "instance.json").read_bytes()
    evidence = json.loads(Path("/data/final.json").read_text())
    if evidence["instance_sha256"] != hashlib.sha256(instance).hexdigest():
        raise ValueError("sealed practice instance mismatch")
    panel = seeds()
    files = freeze(Path("/app/output/submission"), ENTRY)
    recorder = Recorder(OUT)
    rows = []
    if files:
        game = Adapter(json.loads(instance), official_seed=panel[0])
        try:
            for i, seed in enumerate(panel, 1):
                if i > 1:
                    game.reset(seed)
                rows.append(race(game, i, recorder))
                print(i, rows[-1]["status"], rows[-1]["gates"], flush=True)
        finally:
            game.close()
    else:
        rows = [dict(race=i, status="no_entry", steps=0, gates=0, time_s=None)
                for i in range(1, RACES + 1)]
        for row in rows:
            recorder.event(dict(race=row["race"], step=0, status="no_entry"))
    result = score(rows)
    event = dict(panel_sha256=hashlib.sha256(json.dumps(panel).encode()).hexdigest(),
                 source_sha256=hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest(),
                 files=files, practice=evidence, results=rows, **result)
    canonical = json.dumps(json.loads(instance), sort_keys=True, separators=(",", ":"), allow_nan=False)
    counters = {"success": result["qualified"], "steps": sum(r["steps"] for r in rows),
                "return": sum(r.get("native_return", 0) for r in rows), "result_valid": 1}
    final = dict(instance_sha256=hashlib.sha256(canonical.encode()).hexdigest(),
                 metrics=result, reason="panel_complete", **counters)
    (OUT / "final.json").write_text(json.dumps(final, indent=2))
    (OUT / "event.json").write_text(json.dumps(event, indent=2))
    render_video(OUT, rows)
    return dict(primary_score=result["completion_rate"], primary_metric="completion_rate",
                native_metrics=result, infra_error=0, **counters)


if __name__ == "__main__":
    try:
        metrics = grade()
    except Exception:
        (OUT / "metrics.json").write_text(json.dumps(dict(success=0, result_valid=False,
                                                         infra_error=1, error_category="infrastructure")))
        raise
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
    (OUT / "reward.json").write_text(json.dumps({k: v for k, v in metrics.items()
                                                if type(v) in (int, float)}))
    (OUT / "reward.txt").write_text(str(metrics["success"]) + "\n")
