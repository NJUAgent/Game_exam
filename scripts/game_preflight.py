"""Read-only preflight: reject malformed suites and inconsistent frozen task assembly before Docker/Harbor."""
import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'game_first_exam/runtime'))
import files_image
from shared_sim import shared_sim
import task_conventions as tc
from config_schema import SUITE_SCHEMA, mapping, positive, text, validate_suite
from game_exams import MergedSuite, load_exam
from game_instances import validate_instance
from game_conditions import report_record
from game_schemas import load_contract, load_schema, register_schemas, schema_paths


def _identity(exam):
    task, config, instance = exam
    name = config.get('task', {}).get('name')
    if not isinstance(name, str) or name.rsplit('/', 1)[-1] != task.name:
        raise ValueError(f'{task.name}: Harbor task name differs from directory')
    owner = tc.BENCHMARK_IDS.get(tc.bench_of(task))
    if owner and owner != exam.benchmark:
        raise ValueError(f'{task.name}: task prefix and benchmark disagree')
    metadata = config['metadata']
    for key, field in (('simulator', 'benchmark'), ('family', 'family'), ('instance_seed', 'seed')):
        if key not in metadata or type(metadata[key]) is not type(instance[field]) or metadata[key] != instance[field]:
            raise ValueError(f'{task.name}: task metadata {key} differs from instance')


def _resources(exam):
    """Check the source before network staging can regenerate any of its derived files."""
    task, config, _ = exam
    seconds = config['agent']['timeout_sec']
    positive(seconds, 'agent timeout')
    if int(seconds) != seconds:
        raise ValueError(f'{task.name}: time budget must be whole seconds')
    env = config['environment']
    for field in ('cpus', 'memory_mb', 'storage_mb'):
        if type(env.get(field)) is not int or env[field] <= 0:
            raise ValueError(f'{task.name}: resource {field} must be a positive integer')
    monitor = tc.rcb_monitor_inject
    compose = (task / 'environment/docker-compose.yaml').read_text()
    caps = monitor.applied_caps(config, compose)
    errors = tc.resource_rule_errors(task, caps, env.get('gpu_types'))
    if errors:
        raise ValueError(f'{task.name}: resource policy mismatch: ' + ', '.join(errors))
    if monitor.render_compose(compose, exam.mode, caps, config['metadata'].get('monitor_start_after')) != compose:
        raise ValueError(f'{task.name}: resource monitor or service caps differ from the generated configuration')
    limits = monitor.limits_json(task, config, caps)
    for relative in ('environment/rcb_monitor/limits.json', 'tests/rcb_limits.json'):
        if json.loads((task / relative).read_bytes()) != limits:
            raise ValueError(f'{task.name}: {relative} differs from applied resource limits or time budget')
    if exam.mode in tc.SIDECAR_MODES and tc.set_wall_clock(compose, int(seconds), task.name) != compose:
        raise ValueError(f'{task.name}: simulator time budget differs from Harbor')
    if re.findall(tc.CUTOFF_RE, (task / 'instruction.md').read_text()) != [str(int(seconds))]:
        raise ValueError(f'{task.name}: instruction time budget differs from Harbor')


_SEAL = tomllib.loads(tc.rcb_monitor_inject.HOOK)['verifier']['collect'][0]
_STOP = {'command': 'kill -9 -1 2>/dev/null; exit 0', 'timeout_sec': 30}


def _collection(exam, schema):
    """Benchmark contracts own the order and any engine-specific hooks."""
    tc.rcb_monitor_inject.check_artifact(exam.config)
    hooks = exam.config['verifier'].get('collect', [])
    expected = {'rcb_monitor': _SEAL}
    for name in ('main', *getattr(schema, 'EXTRA_AGENT_SERVICES', ())):
        expected[name] = dict(_STOP, service=name)
    for name, hook in expected.items():
        if [item for item in hooks if item.get('service') == name] != [hook]:
            raise ValueError(f'{exam.name}: invalid {name} collection hook')


def validate_task(row, task_path=None, *, images=None, schemas=None, prepared=False):
    """Check a suite entry or a standalone task with no suite binding."""
    from game_instructions import validate_instructions

    exam = load_exam(task_path if task_path is not None else tc.task_dir(row['name']))
    task, config, instance = exam
    if row is not None and (exam.name, exam.benchmark, exam.family) != (row['name'], row['benchmark'], row['family']):
        raise ValueError(f'{task.name}: suite and instance disagree')
    schema = load_schema(exam.benchmark)
    validate_instance(instance)
    _identity(exam)
    report_record(instance, exam.mode, None)
    shared_sim(task, config)
    verifier = config['verifier']
    if verifier['environment_mode'] != 'separate' or verifier['network_mode'] != 'no-network':
        raise ValueError(f'{task.name}: verifier isolation is required')
    validate_instructions(task, config, prepared=prepared)
    _resources(exam)
    _collection(exam, schema)

    if images is None:
        images = files_image.binding_index()
    schema_file = (schema_paths() if schemas is None else schemas)[exam.benchmark]
    contract = load_contract(exam.benchmark)
    mirror = contract.validate_layout(exam, schema, images=images, schema_file=schema_file)
    # Each contract locates its runtime copy. Compare it here for every Benchmark.
    if (not isinstance(mirror, Path) or not mirror.is_file()
            or not mirror.resolve().is_relative_to(task.resolve() / 'environment')
            or json.loads(mirror.read_text()) != instance):
        raise ValueError(f'{task.name}: runtime and verifier instances differ')

    # Check last so malformed tasks get the specific assembly error first.
    if (task / 'DIGEST').read_text().strip() != tc.digest(task):
        raise ValueError(f'{task.name}: stale task digest; normalize before running')
    return exam


def validate_metrics(plans, rows=()):
    metrics = {}
    for task, _, instance in plans.values():
        previous = metrics.setdefault(instance['benchmark'], instance['metric_spec'])
        if previous != instance['metric_spec']:
            raise ValueError(f'{task.name}: incompatible metric definitions within benchmark')
    # A task filter must not hide a different scoring definition. No Dockerfile,
    # image layer, or environment checks are needed for the unselected siblings.
    for row in rows:
        name, benchmark = row['name'], row['benchmark']
        if name in plans or benchmark not in metrics:
            continue
        instance = json.loads((tc.task_dir(name) / 'tests/instance.json').read_bytes())
        if not isinstance(instance, dict) or (instance.get('benchmark'), instance.get('family')) != (benchmark, row['family']):
            raise ValueError(f'{name}: suite and instance disagree')
        if instance.get('metric_spec') != metrics[benchmark]:
            raise ValueError(f'{name}: incompatible metric definitions within benchmark')


def _image_refs(plans, images):
    """Index each chosen task's image references once, even in overlapping suites."""
    references = {spec['image']: name for name, spec in images[0].items()}
    by_task = {}
    for task_name, (task, _, _) in plans.items():
        used = by_task[task_name] = set()
        for dockerfile in task.rglob('Dockerfile'):
            content = dockerfile.read_text()
            used.update(name for reference, name in references.items() if reference in content)
    return by_task


def required_images(plans):
    refs = _image_refs(plans, files_image.binding_index())
    return {name for used in refs.values() for name in used}


def _validate_images(plans, images, suite=None):
    """Match each source's own image set. A different suite cannot supply a missing declaration."""
    refs = _image_refs(plans, images)
    if suite is not None:
        for source in (suite, *getattr(suite, 'sources', ())):
            selected = [row['name'] for row in source['tasks'] if row['name'] in refs]
            used = {image for task in selected for image in refs[task]}
            declared = set(source['files_images'])
            # A partially selected source may also declare images for omitted tasks.
            if not used <= declared or (len(selected) == len(source['tasks']) and used != declared):
                raise ValueError(f"{source['name']}: suite files_images differs from the images required by its tasks")
    for name in sorted({name for used in refs.values() for name in used}):
        manifest, _ = files_image.oci(name)
        if images[0][name]['image'].split('@')[-1] != 'sha256:' + hashlib.sha256(manifest).hexdigest():
            raise ValueError(f'{name}: stale files image digest')


def validate_local_tasks(paths, *, prepared=False):
    """Apply the same task and metric checks to standalone or private exams."""
    images, schemas = files_image.binding_index(), schema_paths()
    plans = {}
    for path in paths:
        task = Path(path).resolve()
        if task.name in plans:
            raise ValueError(f'{task.name}: duplicate local game task')
        plans[task.name] = validate_task(None, task, images=images, schemas=schemas, prepared=prepared)
    validate_metrics(plans)
    if not prepared:  # Staging already verified the source OCI layers before the build.
        _validate_images(plans, images)
    return plans


def validate_declaration(suite):
    """Check index data only. The frozen runtime's validate_suite requires imported schemas."""
    mapping(suite, {'schema_version', 'name', 'tier', 'version', 'files_images', 'tasks'}, label='suite')
    if suite['schema_version'] != SUITE_SCHEMA or suite['tier'] not in ('smoke', 'development', 'evaluation'):
        raise ValueError('unsupported suite schema/tier')
    text(suite['name'], 'suite name')
    text(suite['version'], 'suite version')
    images = suite['files_images']
    if (not isinstance(images, list) or not images
            or any(not isinstance(n, str) or not re.fullmatch(r'[a-z0-9-]+', n) for n in images)
            or len(set(images)) != len(images)):
        raise ValueError('invalid files_images')
    if not isinstance(suite['tasks'], list) or not suite['tasks']:
        raise ValueError('empty task suite')
    seen = set()
    for row in suite['tasks']:
        mapping(row, {'name', 'benchmark', 'family'}, label='suite task')
        for key, value in row.items():
            text(value, key)
        name = row['name']
        if Path(name).name != name or name in seen:
            raise ValueError(f'{name}: invalid or duplicate task')
        seen.add(name)
        if tc.BENCHMARK_IDS.get(tc.bench_of(name)) != row['benchmark']:
            raise ValueError(f'{name}: task prefix and benchmark disagree')


def preflight_selection(suite, selected):
    """Deep-check selected exams and retain score agreement with their benchmark siblings."""
    validate_declaration(suite)
    rows = {row['name']: row for row in suite['tasks']}
    selected = list(selected)
    if not selected:
        raise ValueError('no tasks selected')
    for row in selected:
        if rows.pop(row['name'], None) != row:
            raise ValueError('selection must contain distinct tasks from this suite')
    images, schemas = files_image.binding_index(), schema_paths()
    plans = {row['name']: validate_task(row, images=images, schemas=schemas) for row in selected}
    validate_metrics(plans, rows.values())
    _validate_images(plans, images, suite)
    return plans


def preflight(suite, selected=None):
    """Respect CLI filtering. An explicit unfiltered all-suites check also imports every schema."""
    if selected is not None:
        return preflight_selection(suite, selected)
    if isinstance(suite, MergedSuite):
        register_schemas()
        for source in suite.sources:
            validate_suite(source)
    return preflight_selection(suite, suite.get('tasks', ()))
