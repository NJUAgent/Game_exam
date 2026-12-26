"""Expected frozen bindings for the program submission protocol."""
import json

from benchmark_tools.collected_files import validate_instance
from benchmark_tools.collection import validate_sim_hook
from game_registry import ROOT
from racing_clock import PLUGIN

HARBOR_PLUGINS = (PLUGIN,)


def describe_interface(instance, mode):
    from game_exams import instance_interface
    return dict(instance_interface(instance, mode), action_mode="file", action_method="save",
                timing="development-wall-clock", images=False, control_hz=50, physics_hz=500)


def cutoff_note(bench, name, mode):
    return ("Harbor times development and practice together. Check `status` for remaining wall time. "
            "Save `/app/output/driver.js` before the cutoff. Official laps run after collection.")


def bindings(root, instance):
    practice = instance['practice_tracks']
    official = instance['official_tracks']
    kit = {f'/app/kit/{p.name}': p for p in (root / 'kit').iterdir() if p.is_file()}
    paths = {
        'environment/Dockerfile': {**kit, '/app/kit/service_connection.py': ROOT / 'shared/connection/service_connection.py'},
        'environment/sim/Dockerfile': {'/srv/practice.py': root / 'practice.py', '/srv/adapter.py': root / 'adapter.py'},
        'tests/Dockerfile': {f'/tests/{n}.py': root / f'{n}.py' for n in ('grader', 'render', 'adapter', 'metric_rules', 'instance_schema')},
    }
    for df, prefix, tracks in [('environment/Dockerfile', '/app/kit', practice),
                               ('environment/sim/Dockerfile', '/srv/racing', practice),
                               ('tests/Dockerfile', '/srv/racing', official)]:
        paths[df].update({f'{prefix}/tracks/{t}.json': root / f'tracks/{t}.json' for t in tracks})
        if prefix == '/srv/racing':
            paths[df].update({f'{prefix}/native/{p.relative_to(root / "native")}': p
                for p in (root / 'native').rglob('*') if p.is_file()})
            for n in ('package.json', 'package-lock.json'):
                paths[df][prefix + '/' + n] = root / n
    paths['tests/Dockerfile']['/srv/racing/kit/baseline-driver.js'] = root / 'kit/baseline-driver.js'
    paths['tests/Dockerfile']['/tests/SOURCE.json'] = root / 'SOURCE.json'
    runtime = ROOT / "game_first_exam/runtime"
    paths["tests/Dockerfile"].update({
        "/tests/config_schema.py": runtime / "config_schema.py",
        "/tests/reducers.py": runtime / "reducers.py",
        "/tests/submission_config.py": runtime / "submissions/submission_config.py",
    })
    return paths


def validate_layout(exam, schema, *, images, schema_file):
    """The public kit, practice engine and official engine have different asset scopes."""
    import files_image

    task, config, instance = exam
    if exam.mode != "standard" or config["metadata"].get("protocol") != schema.PROTOCOL:
        raise ValueError("expected a standard racing submission")
    if config["agent"]["timeout_sec"] != instance["development_s"]:
        raise ValueError("racing clock mismatch")
    if exam.agent_instructions.get("by_type") != {"coding": "instruction.md"}:
        raise ValueError("racing requires a coding submission")
    if [h["service"] for h in config["verifier"]["collect"]] != ["rcb_monitor", "main", "sim"]:
        raise ValueError("missing racing practice seal")
    validate_sim_hook(task, config["verifier"]["collect"][-1])
    # Reserve the report's final.json for official metrics, never a practice snapshot.
    if {"source": "/data/final.json", "destination": "data/practice-final.json",
            "service": "sim"} not in config["artifacts"]:
        raise ValueError("missing separate racing practice evidence")
    root = schema_file.parent
    if json.loads((root / "SOURCE.json").read_text())["commit"] != instance["engine_commit"]:
        raise ValueError("racing release differs from the frozen engine")
    for filename, expected in bindings(root, instance).items():
        copied, errors = files_image.copied_from(task / filename, index=images)
        if errors or copied != expected:
            raise ValueError(f"{task.name}: missing or unexpected racing binding in {filename}: {errors}")
    return task / "environment/sim/instance.json"
