"""Run native bot transports in per-bot, offline Docker sandboxes on the local judge host."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import queue
import subprocess
import threading
import time

RUNTIME = "docker.io/library/python:3.12.13-slim-trixie@sha256:d764629ce0ddd8c71fd371e9901efb324a95789d2315a47db7e4d27e78f1b0e9"
SANDBOX = (
    "--network", "none", "--read-only", "--cap-drop", "ALL",
    "--security-opt", "no-new-privileges", "--log-driver", "none",
    "--label", "org.gameexam.benchmark=meowtank",
)
FLAGS = ("-std=c++20", "-O2", "-static", "-pthread")


class InfrastructureError(RuntimeError):
    pass


class CompileFailure(ValueError):
    pass


def docker(*args, timeout=30):
    try:
        return subprocess.run(["docker", *args], check=True, timeout=timeout, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True).stdout.strip()
    except subprocess.CalledProcessError as exc:
        raise InfrastructureError(f"Docker {args[0]} failed: {exc.stderr[-1500:]}") from exc
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise InfrastructureError(f"Docker {args[0]} unavailable") from exc


def image_id(image):
    return docker("image", "inspect", "--format", "{{.Id}}", image)


def readonly(source, target):
    return f"type=bind,src={source},dst={target},readonly"


def remove(name):
    docker("rm", "-f", name)


def compile_bot(image, source, output, kit):
    output.mkdir()
    output.chmod(0o700)
    user = f"{os.getuid()}:{os.getgid()}"
    name = docker(
        "create", *SANDBOX, "--user", user, "--cpus", "2", "--memory", "2g", "--pids-limit", "64",
        "--ulimit", "fsize=67108864:67108864", "--ulimit", "core=0:0",
        # The compiler shares the toolchain image, but only the judge's SDK is an input.
        "--workdir", "/",
        "--tmpfs", "/app:ro,nosuid,nodev,noexec,size=1m",
        "--tmpfs", "/opt:ro,nosuid,nodev,noexec,size=1m",
        "--tmpfs", "/tmp:rw,nosuid,nodev,size=256m,mode=1777",
        "--mount", readonly(source, "/entry.cpp"),
        "--mount", readonly(kit / "tank.hpp", "/sdk/tank.hpp"),
        "--mount", readonly(kit / "tank_main.cpp", "/sdk/tank_main.cpp"),
        "--mount", f"type=bind,src={output},dst=/out",
        "--entrypoint", "/usr/bin/env", image, "-i", "PATH=/usr/bin:/bin", "g++", *FLAGS,
        "-I/sdk", "/entry.cpp", "/sdk/tank_main.cpp", "-o", "/out/bot",
    )
    try:
        with (output / "compile.log").open("wb") as log:
            try:
                attached = subprocess.run(["docker", "start", "-a", name], stdin=subprocess.DEVNULL,
                                          stdout=log, stderr=subprocess.STDOUT, timeout=120)
            except subprocess.TimeoutExpired as exc:
                raise CompileFailure("compile exceeded 120 seconds") from exc
        state = json.loads(docker("inspect", "--format", "{{json .State}}", name))
        if state["Error"] or state["OOMKilled"] or state["Running"]:
            raise InfrastructureError(f"compiler container failed: {state}")
        if attached.returncode and not state["ExitCode"]:
            raise InfrastructureError("compiler transport failed")
        if state["ExitCode"] != 0 or not (output / "bot").is_file():
            raise CompileFailure(f"compiler exit {state['ExitCode']}")
        return output / "bot"
    finally:
        remove(name)


class Transport:
    """Attach to a single bot and measure its own kernel cgroup, including its threads."""

    def __init__(self, image, binary, cpus):
        args = ["create", "-i", *SANDBOX, "--user", "65534:65534", "--memory", "512m",
                "--pids-limit", "64", "--ulimit", "core=0:0",
                "--mount", readonly(binary, "/bot")]
        if cpus:
            args += ["--cpuset-cpus", ",".join(map(str, cpus))]
        # The trusted shell waits until the host has verified the cgroup before exec'ing the untrusted bot.
        self.name = docker(*args, "--entrypoint", "/bin/sh", image, "-c",
                           "IFS= read -r ready && [ \"$ready\" = go ] && exec /usr/bin/env -i /bot")
        self.proc = None
        self.cpu_file = None
        self.last_cpu = 0.0
        try:
            self.proc = subprocess.Popen(["docker", "start", "-ai", self.name], stdin=subprocess.PIPE,
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self._await_meter()
            self.cpu_origin = self._usage()
            self.stdin.write(b"go\n")
            self.stdin.flush()
        except BaseException:
            self.close()
            raise

    def _await_meter(self):
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            pid = int(docker("inspect", "--format", "{{.State.Pid}}", self.name))
            if pid:
                try:
                    lines = Path(f"/proc/{pid}/cgroup").read_text().splitlines()
                except FileNotFoundError:
                    continue
                rel = next((line.removeprefix("0::/") for line in lines if line.startswith("0::/")), "")
                if not rel or not any(part in (self.name, f"docker-{self.name}.scope")
                                      for part in Path(rel).parts):
                    raise InfrastructureError("cannot bind bot CPU usage to its own local cgroup v2")
                self.cpu_file = Path("/sys/fs/cgroup") / rel / "cpu.stat"
                return
            if self.proc.poll() is not None:
                break
            time.sleep(0.015)
        raise InfrastructureError("bot container never became ready")

    def _usage(self):
        lines = self.cpu_file.read_text().splitlines()
        value = next((line.split()[1] for line in lines if line.startswith("usage_usec ")), None)
        if value is None:
            raise InfrastructureError("cgroup has no CPU usage counter")
        return int(value) / 1000

    def cpu_ms(self):
        try:
            current = max(0.0, self._usage() - self.cpu_origin)
            self.last_cpu = max(current, self.last_cpu)
        except FileNotFoundError:
            # The cgroup can vanish before the attach pipe delivers EOF.
            if self.proc.poll() is None and docker("inspect", "--format", "{{.State.Running}}", self.name) == "true":
                raise InfrastructureError("CPU counter disappeared while bot was running")
        return self.last_cpu

    def __getattr__(self, key):
        return getattr(self.proc, key)

    def close(self):
        try:
            remove(self.name)
        finally:
            if self.proc is not None:
                try:
                    self.proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait()
                for stream in (self.proc.stdin, self.proc.stdout, self.proc.stderr):
                    stream.close()


class BotReplies(queue.Queue):
    """Keep wall arrival time independent of the order in which seats are read."""

    deadline = float("inf")

    def get(self, block=True, timeout=None):
        arrived, reading, raw = super().get(block=block, timeout=timeout)
        if raw is not None and arrived > self.deadline:
            # Native receive checks the original wall deadline on an empty read.
            raise queue.Empty
        return reading, raw


@contextmanager
def native_transport(core, image):
    """Use the native turn loop, parser, wall time safeguards and strikes on isolated stdio."""
    native_bot = core.Bot
    meter = core.meter_read

    class Bot(native_bot):
        def __init__(self, binary, limits, caps, affinity):
            self.first_limit, self.turn_limit = limits
            self.first_cap, self.turn_cap = caps
            self.charged = 0.0
            self.strikes = self.calls = self.turn = self._stderr_chars = self.stderr_dropped = 0
            self.dead = None
            self.faults, self.used, self.stderr = [], [], []
            self.lines = BotReplies(maxsize=16)
            self.inputs = queue.Queue(maxsize=4)
            self.closed = threading.Event()
            self.meter_failure = None
            self.proc = Transport(image, binary, affinity)
            self._threads = [
                threading.Thread(target=target, daemon=True)
                for target in (self.read_stdout, self._read_stderr, self.write_stdin)
            ]
            for thread in self._threads:
                thread.start()

        def read_stdout(self):
            try:
                while not self.closed.is_set():
                    raw = self.proc.stdout.readline(core.MAX_LINE + 1)
                    arrived = time.perf_counter()
                    reading = self.proc.cpu_ms()
                    while not self.closed.is_set():
                        try:
                            self.lines.put((arrived, reading, raw or None), timeout=0.1)
                            break
                        except queue.Full:
                            continue
                    if not raw:
                        return
            except (InfrastructureError, OSError, ValueError) as exc:
                if not self.closed.is_set():
                    self.meter_failure = exc

        def write_stdin(self):
            try:
                while not self.closed.is_set():
                    try:
                        frame = self.inputs.get(timeout=0.1)
                    except queue.Empty:
                        continue
                    self.proc.stdin.write(frame)
                    self.proc.stdin.flush()
            except (OSError, ValueError):
                return  # Native receive judges the process exit from the output channel.

        def send(self, text, turn):
            if self.dead:
                return None
            self.turn = turn
            start = self.charged, time.perf_counter()
            try:
                self.inputs.put_nowait(text.encode())
            except queue.Full:
                self.kill(turn, "timeout", "bot stopped reading its input")
                return None
            return start

        def receive(self, started, turn):
            if started is not None:
                cap_ms = self.first_cap if self.calls == 0 else self.turn_cap
                self.lines.deadline = started[1] + cap_ms / 1000
            line = super().receive(started, turn)
            if self.meter_failure is not None:
                raise InfrastructureError("cannot account for a bot response") from self.meter_failure
            return line

        def close(self):
            self.closed.set()
            self.proc.close()
            for thread in self._threads:
                thread.join(timeout=1)

    core.Bot = Bot
    core.meter_read = lambda proc: proc.cpu_ms()
    try:
        yield
    finally:
        core.Bot = native_bot
        core.meter_read = meter
