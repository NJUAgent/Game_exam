"""Bounded JSON transport for submitted Python policies, outside the referee.

No game rules, observations or scoring live here. Consumers choose their native
deadline and interpret failures. Each process leases a UID until cleanup finishes.
"""
import fcntl
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import sys
import tempfile
import time

from sandbox import SubmissionError


class PolicyError(SubmissionError):
    """A complete, consumed worker response reporting an act() exception."""


class Program:
    def __init__(self, source, sandbox, diagnostics, *, recover_errors=False):
        self.box = sandbox
        self.proc = None
        self.lock = None
        self.selector = selectors.DefaultSelector()
        self.buffer = bytearray()
        self.diagnostics = Path(diagnostics)
        self.diagnostics.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.events = []
        self.log = (self.diagnostics / 'stderr.log').open('wb')
        for uid in range(64000, 65000):
            lock = open(f'/tmp/game-program-{uid}.lock', 'a')
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                lock.close()
                continue
            self.lock, self.uid = lock, uid
            break
        else:
            raise RuntimeError('no free policy process identity')
        self.box.uids.add(self.uid)
        self.work = Path(tempfile.mkdtemp(prefix='policy-', dir=sandbox.root))
        self.work.chmod(0o755)
        entry = self.work / 'agent.py'
        shutil.copyfile(source, entry)
        entry.chmod(0o444)
        try:
            self.proc = subprocess.Popen(
                [sys.executable, '-I', '-u', str(Path(__file__).with_name('worker.py')),
                 str(self.uid), str(entry)] + (['--recover-errors'] if recover_errors else []),
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=self.log, cwd=self.work, bufsize=0,
                env={'PATH': '/usr/local/bin:/usr/bin:/bin', 'PYTHONDONTWRITEBYTECODE': '1'})
            self.selector.register(self.proc.stdout, selectors.EVENT_READ)
            os.set_blocking(self.proc.stdin.fileno(), False)
            if self.read(10) != {'ready': True}:
                raise SubmissionError('policy did not initialize')
        except BaseException:
            self.close()
            raise

    def read(self, timeout):
        deadline = time.monotonic() + timeout
        while b'\n' not in self.buffer:
            if not self.selector.select(max(0, deadline-time.monotonic())):
                raise SubmissionError('policy response watchdog expired')
            block = os.read(self.proc.stdout.fileno(), 65536)
            if not block:
                raise SubmissionError('policy exited without a response')
            self.buffer.extend(block)
            if len(self.buffer) > 1024 * 1024:
                raise SubmissionError('policy response exceeded 1 MiB')
        line, _, rest = self.buffer.partition(b'\n')
        self.buffer = bytearray(rest)
        try:
            return json.loads(line)
        except (ValueError, UnicodeError) as exc:
            raise SubmissionError('policy returned invalid JSON') from exc

    def cpu_ns(self):
        # Linux's main-thread scheduler runtime; measured by the trusted parent,
        # not a timing claim supplied by the submitted program.
        return int(Path(f'/proc/{self.proc.pid}/schedstat').read_text().split()[0])

    def ask(self, observation, timeout=60):
        start = time.monotonic()
        try:
            before = self.cpu_ns()
            payload = memoryview(json.dumps(observation, allow_nan=False).encode()+b'\n')
            # A policy may stop reading stdin. Bound sending as well as receiving
            # so a full pipe cannot bypass the native response deadline.
            with selectors.DefaultSelector() as writable:
                writable.register(self.proc.stdin, selectors.EVENT_WRITE)
                while payload:
                    remaining = timeout-(time.monotonic()-start)
                    if remaining <= 0 or not writable.select(remaining):
                        raise SubmissionError('policy request watchdog expired')
                    try:
                        count = os.write(self.proc.stdin.fileno(), payload)
                    except BlockingIOError:
                        continue
                    payload = payload[count:]
            response = self.read(max(0, timeout-(time.monotonic()-start)))
            cpu_ms = (self.cpu_ns()-before)/1e6
            if isinstance(response, dict) and 'error' in response:
                raise PolicyError('policy failed: '+str(response)[:500])
            if not isinstance(response, dict) or 'action' not in response:
                raise SubmissionError('policy failed: '+str(response)[:500])
            self.last_cpu_ms = cpu_ms
            self.events.append({'elapsed_seconds':time.monotonic()-start, 'cpu_ms':cpu_ms})
            return response['action']
        except (BrokenPipeError, ProcessLookupError, FileNotFoundError) as exc:
            raise SubmissionError('policy process exited') from exc

    def close(self):
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.kill()
            self.proc.wait(timeout=10)
            for stream in (self.proc.stdin, self.proc.stdout):
                if stream:
                    stream.close()
        self.selector.close()
        self.log.close()
        (self.diagnostics/'status.json').write_text(json.dumps({
            'exit_code': None if self.proc is None else self.proc.returncode,
            'calls': self.events}, indent=2)+'\n')
        if self.lock is not None:
            self.box.uids.discard(self.uid)
            fcntl.flock(self.lock, fcntl.LOCK_UN)
            self.lock.close()
            self.lock = None
