"""Explicit trusted host registry; runtime tasks instead contain one frozen sibling schema."""
import hashlib
import importlib.util
import sys
from functools import cache

from game_registry import ROOT, get_benchmark, list_benchmarks


def schema_paths():
    return {b.id: b.schema for b in list_benchmarks()}


@cache
def load_schema(name):
    path = get_benchmark(name).checked_schema()
    # Standalone discovery and instruction rendering do not import the runtime.
    runtime = str(ROOT / 'game_first_exam/runtime')
    if runtime not in sys.path:
        sys.path.insert(0, runtime)
    from config_schema import register_instance_schema
    spec = importlib.util.spec_from_file_location('_game_schema_' + name, path)
    schema = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(schema)
        if schema.BENCHMARK != name:
            raise ValueError('registry and schema benchmark disagree')
        return register_instance_schema(schema)
    except Exception as exc:
        raise ValueError(f'{name}: cannot load trusted schema {path}: {exc}') from exc


def load_contract(name):
    # Only the host registry can select code. Never import a path supplied by an Exam.
    return _contract(get_benchmark(name).checked_contract())


@cache
def _contract(path):
    spec = importlib.util.spec_from_file_location('_game_contract_' + path.parent.name + '_' + path.stem, path)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        for hook in ('validate_instance', 'validate_layout', 'describe_interface'):
            if not callable(getattr(module, hook, None)):
                raise ValueError(f'missing {hook}')
        if hasattr(module, 'cutoff_note') and not callable(module.cutoff_note):
            raise ValueError('invalid cutoff_note')
    except Exception as exc:
        raise ValueError(f'cannot load trusted Benchmark contract {path}: {exc}') from exc
    return module


def register_schemas():
    """Explicit full validation for CI, including registrations without public tasks."""
    for name in schema_paths():
        load_schema(name)
        load_contract(name)


def schema_metadata(name):
    schema = load_schema(name)
    path = get_benchmark(name).schema
    return {'contract_version': schema.SCHEMA_VERSION, 'source': str(path.relative_to(ROOT)),
            'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
