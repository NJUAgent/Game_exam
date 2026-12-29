"""Whitelisted host/runtime provenance. Never record container environment or credentials."""
import ast
import hashlib
import importlib.metadata
import json
import os
import platform
import re
import subprocess
import threading
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNNER_VERSION = 'game-harbor/1.10.0'


def command(argv):
    return subprocess.check_output(argv, text=True, stderr=subprocess.DEVNULL, timeout=10).strip()


def report_scope(benchmarks, agent):
    """Derived at launch from validated Exams, and again from the native lock on replay."""
    names = sorted(set(benchmarks))
    if not names or not agent:
        raise ValueError("a game report requires a benchmark and agent")
    return {"benchmarks": names, "agent": agent}


def report_code_metadata(scope=None):
    # Hash the conservative local import closure, including imports inside functions.
    # This includes account_failure_check/retry_policy, which can change the denominator.
    roots = [ROOT / 'scripts', ROOT / 'game_first_exam/runtime', ROOT / 'images/monitor']
    pending = [ROOT / 'scripts' / name for name in
               ('efe.py', 'run_games.py', 'game_reports.py', 'game_harbor.py', 'game_docker.py', 'prepare_games.py')]
    # Registry-selected contracts are loaded by filename, outside static imports.
    from game_registry import get_benchmark, list_benchmarks
    if scope is None:  # Unscoped snapshots retain the original all-or-nothing comparison.
        pending.extend({b.checked_contract() for b in list_benchmarks() if b.contract.is_file()})
    else:
        from game_schemas import load_contract
        for name in scope["benchmarks"]:
            item = get_benchmark(name)
            pending.extend((item.checked_contract(), item.checked_schema()))
            # Some frozen evaluators share code outside their benchmark folder.
            # Only a trusted contract may name those additional dependencies.
            for path in getattr(load_contract(name), "REPORT_SOURCES", ()):
                if not path.resolve().is_relative_to(ROOT / "game_first_exam/benchmarks"):
                    raise ValueError("invalid benchmark report source")
                pending.append(path)
    files = set()
    while pending:
        path = pending.pop()
        if path in files:
            continue
        files.add(path)
        for node in ast.walk(ast.parse(path.read_text())):
            names = []
            search = roots
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ''
                names = [base] + [f'{base}.{a.name}'.strip('.') for a in node.names if a.name != '*']
                if node.level:
                    search = [path.parents[node.level - 1]]
            for name in names:
                if not name:
                    continue
                parts = name.split('.')
                for root in search:
                    for candidate in (root.joinpath(*parts).with_suffix('.py'), root.joinpath(*parts, '__init__.py')):
                        if candidate.is_file():
                            pending.append(candidate)
                    for i in range(1, len(parts)):
                        init = root.joinpath(*parts[:i], '__init__.py')
                        if init.is_file():
                            pending.append(init)
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
    for name, table in (("game_reporting", None), ("game_benchmarks", "benchmarks"), ("game_agents", "agents")):
        relative = f"configs/{name}.toml"
        raw = (ROOT / relative).read_bytes()
        if scope is None:
            hashes[relative] = hashlib.sha256(raw).hexdigest()
            continue
        data = tomllib.loads(raw.decode())
        entries = data[table] if table else data
        keys = [scope["agent"]] if table == "agents" else scope["benchmarks"]
        for key in keys:
            # Pin absence too: adding a rule for this game or Agent changes its interpretation.
            value = json.dumps(entries.get(key), sort_keys=True, separators=(",", ":"), allow_nan=False)
            hashes[f"{relative}#{key}"] = hashlib.sha256(value.encode()).hexdigest()
    return hashes


def frozen_instance_metadata(instance):
    # JSON round-trip freezes a detached, complete instance; no per-game field selection.
    encoded = json.dumps(instance, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return {'instance': json.loads(encoded), 'instance_sha256': hashlib.sha256(encoded.encode()).hexdigest()}


def validate_report_code(snapshot):
    if snapshot.get('report_code_sha256') != report_code_metadata(snapshot.get('report_scope')):
        raise ValueError('report implementation differs from the frozen run (or is unversioned); use the recorded checkout')


def git_metadata(root):
    """Git describes this checkout. Harbor's lock stays authoritative for each Exam."""
    git = ['git', '--no-optional-locks', '-C', str(root), '-c', 'core.preloadIndex=false']
    record = {'git_commit': None, 'git_dirty': None}
    try:
        top, head = command([*git, 'rev-parse', '--show-toplevel', 'HEAD']).splitlines()
        if Path(top).resolve() != root.resolve():
            return {**record, 'git_status': 'not_checkout'}
        record['git_commit'] = head
        # Short-circuit at the first change instead of listing every file in large catalogs.
        for args in (['--cached', 'HEAD'], []):
            result = subprocess.run([*git, 'diff', '--quiet', '--no-ext-diff', '--no-textconv', *args, '--'],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            if result.returncode == 1:
                return {**record, 'git_dirty': True, 'git_status': 'ok'}
            result.check_returncode()
        untracked = command([*git, 'ls-files', '--others', '--exclude-standard', '--directory',
                             '--no-empty-directory', '-z'])
        return {**record, 'git_dirty': bool(untracked), 'git_status': 'ok'}
    except subprocess.TimeoutExpired:
        return {**record, 'git_status': 'timeout'}
    except (OSError, subprocess.CalledProcessError, ValueError):
        return {**record, 'git_status': 'unavailable'}


def runner_metadata():
    enforce = os.environ.get('RCB_LIMITS_ENFORCE', '0')
    if enforce not in {'0', '1'}:
        raise ValueError('RCB_LIMITS_ENFORCE must be 0 or 1')
    sources = [ROOT / 'scripts' / f for f in
               ('game_harbor.py', 'game_reports.py', 'prepare_games.py', 'game_preflight.py', 'game_network.py', 'game_offline.py', 'game_docker.py', 'game_runtime.py')]
    sources += sorted((ROOT / 'game_first_exam/runtime').glob('*.py'))
    return {'version': RUNNER_VERSION, 'harbor_version': importlib.metadata.version('harbor'),
            'python_version': platform.python_version(), 'host_platform': platform.platform(),
            **git_metadata(ROOT),
            'source_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
            'docker_server': json.loads(command(['docker', 'version', '--format', '{{json .Server}}'])),
            'resource_enforcement_requested': int(enforce),
            'interaction_policy': {'automatic_attempt_retries': 0, 'token_budget': None,
                                   'tool_call_budget': None, 'monetary_budget': None,
                                   'model_cost_source': 'Harbor agent_result; null means unavailable'}}


def project_trial(project, trials):
    for trial in trials:
        if project in {trial.lower() + '__env', trial.lower() + '__verifier__trial'}:
            return trial
    return None


class RuntimeCapture:
    """Observe only this job's Compose projects while Harbor still owns the containers."""
    def __init__(self, job):
        self.job = Path(job)
        self.records = {}
        self.errors = []
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True)

    def start(self):
        self.thread.start()

    def sample(self):
        if not self.job.exists():
            return
        trials = [p.name for p in self.job.iterdir() if p.is_dir() and (p / 'config.json').exists()]
        lines = command(['docker', 'ps', '--no-trunc', '--format', '{{json .}}'])
        for line in lines.splitlines():
            if self.stop.is_set():
                break
            item = json.loads(line)
            labels = dict(pair.split('=', 1) for pair in item.get('Labels', '').split(',') if '=' in pair)
            project = labels.get('com.docker.compose.project', '')
            trial = project_trial(project, trials)
            if not trial or item['ID'] in self.records:
                continue
            service = labels.get('com.docker.compose.service', '')
            name = item.get('Names', '')
            # Committed/debug images can inherit Compose labels. Only actual
            # containers created for this frozen Harbor project belong here.
            # Registered game tasks use native Compose-generated names.
            if not isinstance(name, str) or not re.fullmatch(re.escape(project) + r'[-_]' + re.escape(service) + r'[-_]\d+', name):
                continue
            # Do not inspect .Config.Env, command arguments, mounts, or authentication files.
            fmt = '[{{json .Id}},{{json .Image}},{{json .Config.Image}},{{json .HostConfig.Memory}},{{json .HostConfig.NanoCpus}},{{json .HostConfig.PidsLimit}}]'
            values = json.loads(command(['docker', 'inspect', '--format', fmt, item['ID']]))
            image = json.loads(command(['docker', 'image', 'inspect', '--format',
                                       '[{{json .RepoDigests}},{{json .Os}},{{json .Architecture}}]', values[1]]))
            self.records[item['ID']] = {'trial': trial, 'project': project,
                'service': service, 'container_name': name, 'container_id': values[0],
                'image_id': values[1], 'configured_image': values[2], 'repo_digests': image[0] or [],
                'os': image[1], 'architecture': image[2], 'memory_bytes': values[3],
                'nano_cpus': values[4], 'pids_limit': values[5]}

    def run(self):
        while not self.stop.is_set():
            try:
                self.sample()
            except (OSError, subprocess.SubprocessError, ValueError, KeyError) as exc:
                self.errors.append(type(exc).__name__)
            self.stop.wait(.5)

    def finish(self):
        self.stop.set()
        self.thread.join(timeout=35)
        trials = [p.name for p in self.job.iterdir() if p.is_dir() and (p / 'config.json').exists()]
        coverage = {}
        for trial in trials:
            selected = [r for r in self.records.values() if r['trial'] == trial]
            lock_path = self.job / trial / 'lock.json'
            lock = json.loads(lock_path.read_text()) if lock_path.exists() else {}
            from task_conventions import rcb_monitor_inject
            try:
                task = Path(lock['task']['path'])
                compose = (task / 'environment/docker-compose.yaml').read_text()
                services = rcb_monitor_inject.service_names(compose)
                if not {'main', 'rcb_monitor'}.issubset(services):
                    raise ValueError('missing required services')
            except (OSError, KeyError, TypeError, ValueError):
                coverage[trial] = {'complete': False, 'missing_roles': [],
                                   'configuration_error': 'cannot read frozen task services'}
                continue
            # Submission tasks have no sim; other tasks may declare extra services.
            # Reuse the frozen Compose declaration instead of inferring from mode.
            expected = {(trial.lower() + '__env', s) for s in services}
            expected.add((trial.lower() + '__verifier__trial', 'main'))
            missing = expected - {(r['project'], r['service']) for r in selected}
            coverage[trial] = {'complete': not missing, 'missing_roles': sorted(missing)}
        result = {'schema': 'game-runtime-images/1.0', 'containers': list(self.records.values()),
                  'coverage': coverage, 'capture_errors': self.errors,
                  'complete': bool(coverage) and all(r['complete'] for r in coverage.values()) and not self.thread.is_alive()}
        (self.job / 'runtime-images.json').write_text(json.dumps(result, indent=2) + '\n')
        return {'artifact': 'runtime-images.json', 'sha256': hashlib.sha256((self.job / 'runtime-images.json').read_bytes()).hexdigest(),
                'complete': result['complete'], 'container_count': len(result['containers'])}
