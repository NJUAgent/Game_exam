"""Read frozen game exams using the existing Harbor task and verifier files."""
import json
import tomllib
from pathlib import Path
from typing import NamedTuple

import task_conventions as tc


def instance_interface(instance, mode):
    """Public fields shared by Benchmarks that expose their frozen instance interface."""
    return {**instance.get("capabilities", {}), "mode": mode, "protocol": instance.get("protocol"),
            "observation_profile": instance.get("observation_profile")}


def effective_interface(instance, mode):
    from game_schemas import load_contract
    view = load_contract(instance["benchmark"]).describe_interface(instance, mode)
    if not isinstance(view, dict) or view.get("mode") != mode:
        raise ValueError("Benchmark returned an invalid Exam interface")
    if not isinstance(view.get("observation_profile"), str) or not view["observation_profile"].strip():
        raise ValueError("Benchmark returned an incompatible observation_profile")
    return view


class Exam(NamedTuple):
    """Keep the (path, config, instance) tuple interface used by launchers."""

    path: Path
    config: dict
    instance: dict

    @property
    def name(self):
        return self.path.name

    @property
    def mode(self):
        return tc.mode_of(self.path)

    @property
    def interface(self):
        return effective_interface(self.instance, self.mode)

    @property
    def benchmark(self):
        return self.instance['benchmark']

    @property
    def family(self):
        return self.instance['family']

    @property
    def agent_instructions(self):
        return self.config.get('metadata', {}).get('agent_instructions', {})


def load_exam(task_path):
    """Read the source of truth once. game_preflight validates it before use."""
    task = Path(task_path)
    config = tomllib.loads((task / 'task.toml').read_text(encoding='utf-8'))
    instance = json.loads((task / 'tests/instance.json').read_text(encoding='utf-8'))
    if not isinstance(instance, dict) or any(not isinstance(instance.get(k), str) for k in ('benchmark', 'family')):
        raise ValueError(f'{task.name}: instance benchmark and family must be strings')
    return Exam(task, config, instance)


class MergedSuite(dict):
    """Keep source declarations for preflight without adding fields to the suite schema."""

    def __init__(self, suites):
        self.sources = tuple(suites)
        super().__init__(schema_version='game-suite/2.1', version='1.0.0', tier='development',
                         name='games-all-v1.0.0', tasks=merge_suite_rows(self.sources),
                         files_images=sorted({name for s in self.sources for name in s['files_images']}))


def merge_suite_rows(suites):
    """Allow overlapping suites, never a last-writer-wins task definition."""
    rows, origins = {}, {}
    for suite in suites:
        seen = set()
        for row in suite['tasks']:
            name = row['name']
            if name in seen:
                raise ValueError(f'{suite["name"]}: duplicate task {name}')
            seen.add(name)
            if name in rows and rows[name] != row:
                raise ValueError(f'{name}: conflicting task bindings in {origins[name]} and {suite["name"]}')
            rows[name] = row
            origins.setdefault(name, suite['name'])
    return [rows[name] for name in sorted(rows)]
