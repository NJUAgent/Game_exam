"""Timed practice and candidate sealing. The public HTTP service never serves holdout results."""
from datetime import datetime
import json
import os
from pathlib import Path
import signal
import time
from http.server import HTTPServer

from adapter import Adapter
from config_schema import PROTOCOL, validate_instance
from exam_pools import practice_seed
from recording import Recorder
from role_client import PolicyFailure, Roles, dispatch
from server import Handler, digest


def check_source(source):
    validated = Roles()
    validated.install(source)
    if dispatch({'check_source': source}) != {'valid': True}:
        raise ValueError('Policy() or act(obs) failed its local-view interface check')
    return validated.digest


class Exam:
    def __init__(self, instance, output):
        self.cfg = validate_instance(instance)
        self.n = instance['num_agents']
        self.output = output
        output.mkdir(parents=True, exist_ok=True)
        self.rows = json.loads(os.environ.pop('POGEMA_MANIFEST'))
        if len(self.rows) != 10 or digest(self.rows) != instance['initial_state_sha256']:
            raise ValueError('incorrect private holdout manifest')
        self.deadline = None
        self.candidate = self.sha = self.seal_reason = None
        self.practice = self.last = None
        self.attempts = self.registrations = 0

    def clock(self):
        now = time.monotonic()
        if self.deadline is None:
            self.deadline = now + 600
        # Harbor's monitor starts the shared trial clock before the agent can make a request.
        clock_file = Path('/clock/usage.json')
        if clock_file.exists():
            usage = json.loads(clock_file.read_text())
            cutoff = usage.get('deadline_utc')
            if cutoff:
                remaining = datetime.fromisoformat(cutoff.replace('Z','+00:00')).timestamp() - time.time()
                self.deadline = min(self.deadline, now + max(0, remaining))
        return max(0.0, self.deadline - now)

    def seal(self, reason):
        if self.seal_reason is None:
            self.seal_reason = reason
            self.stop_practice('sealed')
            if self.candidate is not None:
                (self.output / 'sealed.py').write_text(self.candidate, encoding='utf-8')

    def open_for_changes(self):
        if self.clock() == 0:
            self.seal('deadline')
        if self.seal_reason:
            raise ValueError('candidate sealed')

    def stop_practice(self, reason):
        if self.practice:
            a = self.practice
            count = sum(t is not None for t in a.arrivals)
            self.last.update(steps=a.tick, arrived=count, ISR=count/self.n, CSR=int(count==self.n), state=reason)
            a.close()
            self.practice = None

    def command(self, path, body):
        if not isinstance(body, dict):
            raise ValueError('expected JSON object')
        if path == '/finish' and body == {} and self.seal_reason:
            return self.status()
        self.open_for_changes()
        if path == '/candidate' and set(body) == {'source'}:
            source = body['source']
            candidate_sha = check_source(source)
            self.open_for_changes()
            self.candidate, self.sha = source, candidate_sha
            self.registrations += 1
        elif path == '/practice' and set(body) == {'index', 'source'}:
            seed = practice_seed(self.n, body['index'])
            check_source(body['source'])
            self.open_for_changes()
            self.stop_practice('replaced')
            dispatch({'reset': True})
            a = Adapter(dict(self.cfg, seed=seed))
            a.roles.install(body['source'])
            self.practice = a
            self.attempts += 1
            self.last = dict(index=body['index'], attempt=self.attempts, state='running', steps=0)
        elif path == '/stop' and not body:
            self.stop_practice('stopped')
        elif path == '/finish' and not body:
            if self.candidate is None:
                raise ValueError('register a candidate before early submission')
            self.seal('submitted')
        else:
            raise ValueError('unknown request or fields')
        return self.status()

    def status(self):
        return dict(time_left_s=round(self.clock(), 2), sealed=self.seal_reason is not None,
                    candidate_sha256=self.sha, practice=self.last)

    def pump(self):
        if self.deadline is not None and self.clock() == 0:
            self.seal('deadline')
        if self.practice:
            try:
                t = self.practice.step('advance')
            except PolicyFailure:
                self.stop_practice('policy_error')
            else:
                self.last['steps'] = self.practice.tick
                if t.terminated or t.truncated:
                    self.stop_practice('completed')

    def score(self):
        started = time.monotonic()
        result = []
        for index, item in enumerate(self.rows, 1):
            a = Adapter(dict(self.cfg, seed=item['seed']))
            recorder = Recorder(self.output / 'episodes' / f'{index:02d}')
            try:
                if a.fingerprint() != item['initial']:
                    raise ValueError('native initial state mismatch')
                recorder.frame(a.frame())
                failed = self.candidate is None
                if not failed:
                    dispatch({'reset': True})
                    a.roles.install(self.candidate)
                    while True:
                        try:
                            t = a.step('advance')
                        except PolicyFailure:
                            failed = True
                            break
                        recorder.event(dict(step=a.tick, reward=t.reward, state_sha256=a.fingerprint()))
                        recorder.frame(a.frame())
                        if t.terminated or t.truncated:
                            break
                count = sum(t is not None for t in a.arrivals)
                result.append(dict(**item, index=index, policy_sha256=self.sha, steps=a.tick, arrived=count,
                                   arrival_steps=a.arrivals, native=a.native, failed=failed,
                                   ISR=0 if failed else count/self.n, CSR=int(not failed and count==self.n)))
            finally:
                recorder.close()
                a.close()
            if recorder.error:
                raise RuntimeError('formal replay capture failed')
        total = sum(x['arrived'] for x in result)
        metrics = dict(episodes=result, ISR=sum(x['ISR'] for x in result)/10,
                       CSR=sum(x['CSR'] for x in result)/10, policy_sha256=self.sha,
                       seal_reason=self.seal_reason, practice_runs=self.attempts, candidate_updates=self.registrations)
        final = dict(schema=PROTOCOL, finalized=True, reason='agent_finished', end_source='agent',
                     success=metrics['CSR']==1, terminated=False, truncated=False, budget_exhausted=False,
                     result_valid=True, sim_error=0, error=None, error_category=None, invalid_actions=0,
                     steps=sum(x['steps'] for x in result), elapsed_seconds=time.monotonic()-started,
                     instance_sha256=digest(self.cfg), metrics=metrics, **{'return':total},
                     **{k:self.cfg[k] for k in ('benchmark','env_id','seed','max_steps','initial_state_sha256')})
        tmp = self.output/'final.json.tmp'
        tmp.write_text(json.dumps(final, allow_nan=False))
        tmp.replace(self.output/'final.json')
        (self.output/'collection.ready').touch()


class PracticeHandler(Handler):
    def do_GET(self):
        exam = self.server.exam
        if self.path == '/spec':
            return self.reply(200, dict(protocol=PROTOCOL, roles=exam.n, practice_maps=64, formal_games=10))
        if self.path == '/status':
            return self.reply(200, exam.status())
        self.reply(404, {'error':'unknown endpoint'})

    def do_POST(self):
        try:
            length = int(self.headers.get('Content-Length', 0))
            if not 0 < length <= 65536:
                raise ValueError('invalid request length')
            response = self.server.exam.command(self.path, json.loads(self.rfile.read(length)))
        except (TypeError, ValueError, RecursionError) as exc:
            return self.reply(400, {'error':str(exc)})
        self.reply(200, response)


def main():
    output = Path('/data')
    exam = Exam(json.loads(Path('/srv/instance.json').read_text()), output)
    collect = False
    def request_collection(*_):
        nonlocal collect
        collect = True
    signal.signal(signal.SIGUSR1, request_collection)
    (output/'server.pid').write_text(str(os.getpid()))
    with HTTPServer(('0.0.0.0',8000), PracticeHandler) as http:
        http.exam = exam
        while not collect:
            http.timeout = 0.001 if exam.practice else 0.1
            http.handle_request()
            exam.pump()
    exam.seal('session_end')
    exam.score()
    while True:
        signal.pause()


if __name__ == '__main__':
    main()
