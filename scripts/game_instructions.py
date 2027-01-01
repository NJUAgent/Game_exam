"""Select an Exam's task prompt on the host. Never load an Agent or parse its strategy."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import tomllib
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from game_agent_config import effective_agent_id

DEFAULT = "instruction.md"
AGENTS = Path(__file__).resolve().parents[1] / "configs/game_agents.toml"
PIN = "instruction_sources_sha256"
SELECTION = "instruction_selection"


# Names and capabilities in the frozen instance identify the original task.
# The trusted staging path selects a particular public player view, never the
# model or an HTTP query. A simulator may support multiple sensor projections.
SIM_VIEWS = {
    "towermind": {"direct_llm": "player-json-v1", "direct_vlm": "player-json-rgb-v1"},
    "mazebench": {"direct_llm": "ascii-v1", "direct_vlm": "native-3d-v1"},
    "gtagym": {"direct_vlm": "text-goal-rgb-v1"},
    "openra_rl": {"direct_llm": "live-openenv-text-v1"},
}


def simulator_view(benchmark, selection):
    kind = selection["agent_type"]
    profiles = SIM_VIEWS.get(benchmark, {})
    if kind not in profiles or selection["source"] == DEFAULT:
        return None
    if selection["agent_id"] != "agents.direct.agent:DirectModelAgent":
        raise ValueError("This player view requires the registered direct controller")
    return profiles[kind]


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def check_type(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", value):
        raise ValueError(f"invalid game agent type: {value!r}")
    return value


@dataclass(frozen=True)
class _Registry:
    hints: dict[str, str]
    bindings: dict[str, dict]


def _profiles(value):
    """Only an Agent may list alternatives. An Exam still selects one exact profile."""
    names = [value] if isinstance(value, str) else value
    if (not isinstance(names, list) or not names
            or any(not isinstance(s, str) or not s or s != s.strip() or "*" in s or "?" in s for s in names)
            or len(set(names)) != len(names)):
        raise ValueError("observation_profile requires unique, nonempty, literal names")
    return tuple(names)


@cache
def _registry() -> _Registry:
    """Static type hints and per-option bindings. Never import evaluated code."""
    cfg = tomllib.loads(AGENTS.read_text())
    if set(cfg) != {"agents"} or not isinstance(cfg["agents"], dict):
        raise ValueError("invalid game agent registry")
    hints, bindings = {}, {}
    fields = {"type", "mode", "protocol", "timing", "action_mode", "action_method", "images", "observation_profile"}
    for key, row in cfg["agents"].items():
        if not key.strip() or not isinstance(row, dict):
            raise ValueError(f"invalid game agent entry: {key!r}")
        if set(row) == {"type"}:
            hints[key] = check_type(row["type"])
            continue
        if (set(row) != {"type_from", "variants"} or not isinstance(row["type_from"], str)
                or not row["type_from"].isidentifier() or not isinstance(row["variants"], dict)
                or not row["variants"]):
            raise ValueError(f"invalid game agent entry: {key!r}")
        types = set()
        for option, variant in row["variants"].items():
            # Each alternative is an exact input/action tuple on the same protocol.
            # Do not take a cross product of profile, image and action lists.
            alternatives = variant.pop("also", []) if isinstance(variant, dict) else []
            if not isinstance(alternatives, list):
                raise ValueError("invalid alternative interfaces")
            if (not option.strip() or not isinstance(variant, dict) or set(variant) - fields
                    or not isinstance(variant.get("images", False), bool)
                    or any(not isinstance(v, str) or not v.strip() for k, v in variant.items()
                           if k not in {"images", "observation_profile"})):
                raise ValueError(f"invalid instruction variant: {key!r}/{option!r}")
            if "observation_profile" in variant:
                variant["observation_profile"] = _profiles(variant["observation_profile"])
            if alternatives:
                names = set(variant.get("observation_profile", ()))
                for other in alternatives:
                    if (not isinstance(other, dict) or set(other) != {"action_mode", "images", "observation_profile"}
                            or type(other["images"]) is not bool or other["action_mode"] not in ("enum", "text")):
                        raise ValueError("invalid alternative interface")
                    profiles = _profiles(other["observation_profile"])
                    if names.intersection(profiles):
                        raise ValueError("ambiguous observation profile")
                    names.update(profiles)
                    other["observation_profile"] = profiles
                variant["also"] = alternatives
            name = check_type(variant.get("type"))
            if name in types:
                raise ValueError(f"ambiguous instruction type for {key!r}: {name}")
            types.add(name)
        bindings[key] = row
    return _Registry(hints, bindings)


def bound_types():
    """Only option-bound instructions may be omitted from a generic job."""
    registry = _registry()
    types = {v["type"] for row in registry.bindings.values() for v in row["variants"].values()}
    return types - set(registry.hints.values())


@dataclass(frozen=True)
class Target:
    agent_id: str | None
    agent_type: str | None
    explicit: bool = False

    @property
    def binding(self):
        return _registry().bindings.get(self.agent_id)


def target(agent_id, override=None, *, kwargs=None):
    rule = _registry().bindings.get(agent_id)
    if rule:
        key = rule["type_from"]
        value = (kwargs or {}).get(key)
        if not isinstance(value, str) or value not in rule["variants"]:
            raise ValueError(f"{agent_id} requires kwargs.{key} in {list(rule['variants'])}")
        kind = rule["variants"][value]["type"]
        if override is not None and override != kind:
            raise ValueError(f"{key}={value} requires --game-agent-type {kind}")
        return Target(agent_id, kind, explicit=override is not None)
    if override is not None:
        return Target(agent_id, check_type(override), True)
    return Target(agent_id, _registry().hints.get(agent_id))


def _routes(config):
    routes = config["metadata"].get("agent_instructions", {})
    if not isinstance(routes, dict) or set(routes) - {"by_agent", "by_type"}:
        raise ValueError("invalid metadata.agent_instructions")
    for kind, entries in routes.items():
        if not isinstance(entries, dict) or not entries:
            raise ValueError(f"missing instruction routes in {kind}")
        for key, path in entries.items():
            if kind == "by_type":
                check_type(key)
            elif not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.:/-]*", key):
                raise ValueError(f"invalid agent ID: {key!r}")
            if path != DEFAULT and (not isinstance(path, str)
                    or not re.fullmatch(r"instructions/[A-Za-z0-9_][A-Za-z0-9._-]*\.md", path)):
                raise ValueError(f"invalid instruction path: {path!r}")
    return routes


def declared_for(config, agent_type):
    # A prompt written for a single agent does not target every agent of its type.
    return agent_type in _routes(config).get("by_type", {})


def select_instruction(config, who):
    routes = _routes(config)
    if who.agent_id in routes.get("by_agent", {}):
        return "agent", routes["by_agent"][who.agent_id]
    if who.agent_type in routes.get("by_type", {}):
        return "agent_type", routes["by_type"][who.agent_type]
    return "default", DEFAULT


def validate_target(exam, who):
    """Validate only the interface fields declared by this Agent's selected variant."""
    if not who.binding:
        return
    variant = next((v for v in who.binding["variants"].values() if v["type"] == who.agent_type), None)
    if variant is None:
        raise ValueError(f"{exam.name}: prepared agent type differs from registry")
    if select_instruction(exam.config, who)[1] == DEFAULT:
        raise ValueError(f"{exam.name}: select an Exam with a dedicated {who.agent_type} instruction")
    actual = exam.interface
    for other in variant.get("also", ()):
        if actual.get("observation_profile") in other["observation_profile"]:
            variant = {**variant, **other}
            break
    for key, expected in variant.items():
        if key in ("type", "also"):
            continue
        value = actual.get(key)
        if key == "observation_profile":
            matches = isinstance(value, str) and value in expected
        else:
            matches = type(value) is type(expected) and value == expected
        if not matches or (key == "protocol" and exam.mode != "privileged"
                           and exam.config["metadata"].get(key) != expected):
            raise ValueError(f"{exam.name}: incompatible {key} for {who.agent_type}")


def _read(task, name):
    path = task / name
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"{task.name}: missing or unsafe instruction {name}")
    data = path.read_bytes()
    if not data.decode("utf-8").strip():
        raise ValueError(f"{task.name}: empty instruction {name}")
    return data


def _sources(task, config):
    routes = _routes(config)
    names = {path for entries in routes.values() for path in entries.values()} - {DEFAULT}
    directory = task / "instructions"
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        raise ValueError(f"{task.name}: invalid instructions directory")
    if directory.is_dir():
        extra = {f"instructions/{p.name}" for p in directory.iterdir()} - names
        if extra:
            raise ValueError(f"{task.name}: undeclared instructions: {sorted(extra)}")
    # Harbor's Packager only hashes the root instruction.md. Pin all alternatives
    # indirectly through task.toml, preserving the exact native package digest.
    sources = {}
    for name in sorted(names):
        raw = _read(task, name)
        _body(task, name, raw)
        sources[name] = _sha(raw)
    return sources


def _body(task, name, data):
    # Footer sections are rendered from the default Exam and its runtime policy.
    body = re.split(r"(?m)^## External material\n", data.decode("utf-8").replace("\r\n", "\n"), 1)[0].rstrip()
    if not body or re.search(r"(?m)^## (?:Resources|Time limit|External material)\s*$", body):
        raise ValueError(f"{task.name}: invalid instruction body in {name}")
    return body


def _pin(sources):
    return _sha(json.dumps(sources, sort_keys=True).encode()) if sources else None


def normalize_sources(task):
    import task_conventions as tc
    config = tc.task_toml(task)
    md = config["metadata"]
    if SELECTION in md:
        return
    pin = _pin(_sources(task, config))
    if not md.get("agent_instructions") and md.get(PIN) == pin:
        return
    path = task / "task.toml"
    # The monitor moves [verifier.env] to the end. Keep a following prompt table
    # canonical on the first normalization too, before computing the digest.
    text = re.sub(r"\n{3,}(?=\[metadata\.agent_instructions[.\]])", "\n\n", path.read_text())
    if md.get(PIN) != pin:
        text = tc.metadata_sub(text, rf"(?m)^{PIN}\s*=.*\n", "")
        if pin:
            text = tc.metadata_insert(text, f'{PIN} = "{pin}"\n')
    if tomllib.loads(text)["metadata"].get(PIN) != pin:
        raise ValueError(f"{task.name}: cannot normalize {PIN}")
    tc.write_if_changed(path, text)


def validate_instructions(task, config, *, prepared=False):
    if (task / "task.toml").is_symlink():
        raise ValueError(f"{task.name}: unsafe task.toml")
    data = _read(task, DEFAULT)
    md = config["metadata"]
    if SELECTION in md:
        if not prepared:
            raise ValueError(f"{task.name}: use the original Exam for instruction selection")
        # A prepared directory is self-contained and has no candidate prompt files.
        _validate_selection(task, config, data)
        return
    if _pin(_sources(task, config)) != md.get(PIN):
        raise ValueError(f"{task.name}: stale instruction sources, normalize the task")


def install_instruction(task, config, who):
    """Replace only the body. Preserve Exam policy even for an independently authored file."""
    validate_instructions(task, config)
    reason, name = select_instruction(config, who)
    data = _read(task, name)
    default_data = data if name == DEFAULT else _read(task, DEFAULT)
    if name != DEFAULT:
        default = (task / DEFAULT).read_text()
        heading = "## External material\n"
        _, sep, tail = default.partition("\n" + heading)
        if not sep:
            raise ValueError(f"{task.name}: missing Exam policy footer")
        body = _body(task, name, data)
        (task / DEFAULT).write_text(body + "\n" + sep + tail)
    return dict(agent_id=who.agent_id or "", agent_type=who.agent_type or "",
                explicit_type=who.explicit, selected_by=reason, source=name,
                default_sha256=_sha(default_data),
                source_sha256=_sha(data), exam_digest=(task / "DIGEST").read_text().strip())


def freeze_selection(task, selection):
    """Called only on a disposable copy, after network and resource normalization."""
    import task_conventions as tc
    if (task / "instructions").is_dir():
        shutil.rmtree(task / "instructions")
    fields = dict(selection, effective_sha256=_sha(_read(task, DEFAULT)))
    with (task / "task.toml").open("a", encoding="utf-8") as stream:
        stream.write(f"\n[metadata.{SELECTION}]\n")
        for key, value in fields.items():
            stream.write(f"{key} = {json.dumps(value)}\n")
    (task / "DIGEST").write_text(tc.digest(task) + "\n")


def _validate_selection(task, config, data):
    entry = config["metadata"][SELECTION]
    expected = {"agent_id", "agent_type", "explicit_type", "selected_by", "source",
                "source_sha256", "exam_digest", "effective_sha256"}
    # Copies staged before provenance 1.1 retain only the selected source hash.
    if isinstance(entry, dict) and "default_sha256" in entry:
        expected.add("default_sha256")
    if (not isinstance(entry, dict) or set(entry) != expected
            or type(entry["explicit_type"]) is not bool
            or any(not isinstance(entry[k], str) for k in expected - {"explicit_type"})
            or not re.fullmatch(r"sha256:[0-9a-f]{64}", entry["exam_digest"])
            or not re.fullmatch(r"[0-9a-f]{64}", entry["source_sha256"])
            or ("default_sha256" in entry
                and (not re.fullmatch(r"[0-9a-f]{64}", entry["default_sha256"])
                     or (entry["source"] == DEFAULT and entry["source_sha256"] != entry["default_sha256"])))
            or entry["effective_sha256"] != _sha(data)
            or (task / "instructions").exists() or (task / "instructions").is_symlink()):
        raise ValueError(f"{task.name}: invalid prepared instruction record")
    who = Target(entry["agent_id"] or None, entry["agent_type"] or None, entry["explicit_type"])
    if who.binding:
        from game_exams import Exam
        exam = Exam(task, config, json.loads((task / "tests/instance.json").read_bytes()))
        validate_target(exam, who)
        if simulator_view(exam.benchmark, entry):
            compose = (task / "environment/docker-compose.yaml").read_text()
            sim = re.split(r"\n  \S", compose.partition("\n  sim:\n")[2], maxsplit=1)[0]
            if (compose.count("GAME_DIRECT_VIEW") != 1
                    or f"      GAME_DIRECT_VIEW: {who.agent_type}" not in sim.splitlines()):
                raise ValueError(f"{task.name}: simulator and prepared player view disagree")
    elif who != target(who.agent_id, who.agent_type if who.explicit else None):
        raise ValueError(f"{task.name}: prepared agent type differs from registry")
    if select_instruction(config, who) != (entry["selected_by"], entry["source"]):
        raise ValueError(f"{task.name}: prepared instruction does not match declared route")
    return entry


def instruction_record(task, config, agent_id):
    """Bind the delivered task file to the effective native Agent, including import paths."""
    data = _read(task, DEFAULT)
    selection = config["metadata"].get(SELECTION)
    if agent_id in _registry().bindings and not (isinstance(selection, dict) and selection.get("agent_id")):
        raise ValueError(f"{task.name}: prepare this agent's instruction via --game-suite or -p")
    if SELECTION not in config["metadata"]:
        if select_instruction(config, target(agent_id))[1] != DEFAULT:
            raise ValueError(f"{task.name}: prepare this agent's instruction via --game-suite or -p")
        return dict(agent_id=agent_id, agent_type=_registry().hints.get(agent_id, ""),
                    selected_by="default", source=DEFAULT, effective_sha256=_sha(data))
    entry = _validate_selection(task, config, data)
    if entry["agent_id"] and entry["agent_id"] != agent_id:
        raise ValueError(f"{task.name}: prepared instruction belongs to a different agent")
    if not entry["agent_id"]:
        who = target(agent_id, entry["agent_type"] if entry["explicit_type"] else None)
        reason, source = select_instruction(config, who)
        if source != entry["source"]:
            raise ValueError(f"{task.name}: prepare this agent's instruction via --game-suite or -p")
        return dict(entry, agent_id=agent_id, agent_type=who.agent_type or "", selected_by=reason)
    return entry


def agent_instruction_record(task, config, agent):
    """Recheck the resolved Harbor Agent against the frozen prompt before execution and reporting."""
    agent_id = effective_agent_id(agent)
    record = instruction_record(task, config, agent_id)
    expected = target(agent_id, record["agent_type"] if record.get("explicit_type") else None,
                      kwargs=getattr(agent, "kwargs", None))
    if record["agent_type"] != (expected.agent_type or ""):
        raise ValueError(f"{task.name}: Agent options differ from prepared instruction")
    return record


class InstructionGuard:
    """Recheck final Harbor configuration before trials, independently of GameRecords."""
    async def on_job_start(self, job):
        for entry in job.config.tasks:
            if not entry.path:
                raise ValueError("routed instructions require local prepared game tasks")
            task = Path(entry.path)
            config = tomllib.loads((task / "task.toml").read_text())
            for agent in job.config.agents:
                agent_instruction_record(task, config, agent)

    async def on_job_end(self, job_result):
        pass
