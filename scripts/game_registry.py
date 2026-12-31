"""Trusted, data-only benchmark discovery for the host. Never import engines or adapters here."""
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "configs/game_benchmarks.toml"
SOURCES = ROOT / "game_first_exam/benchmarks"


@dataclass(frozen=True)
class Benchmark:
    id: str
    label: str
    task_dir: str
    prefix: str
    schema: Path
    contract: Path
    cutoff_notes: dict[str, str] = field(default_factory=dict, hash=False)

    def checked_contract(self) -> Path:
        if not self.contract.is_file() or self.contract.resolve() != self.contract:
            raise ValueError(f"{self.id}: invalid or missing trusted contract {self.contract}")
        return self.contract

    def checked_schema(self) -> Path:
        """Validate the source before any code is loaded from this benchmark."""
        if not self.schema.is_file() or self.schema.resolve() != self.schema:
            raise ValueError(f"{self.id}: invalid or missing trusted schema {self.schema}")
        return self.schema


def load_registry(path: Path = REGISTRY, *, check_files=True) -> dict[str, Benchmark]:
    """Read in declaration order. CLI aliases and task prefixes must be unambiguous."""
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    if set(data) != {"benchmarks"} or not isinstance(data["benchmarks"], dict) or not data["benchmarks"]:
        raise ValueError("invalid trusted game registry")
    result = {}
    aliases = {}
    for name, fields in data["benchmarks"].items():
        if (not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", name)
                or not isinstance(fields, dict) or not {"label", "schema", "contract"} <= fields.keys()
                or fields.keys() - {"label", "schema", "contract", "prefix", "task_dir", "cutoff_notes", "parent"}
                or any(not isinstance(v, str) or not v or v.strip() != v or not v.isprintable()
                       for k, v in fields.items() if k != "cutoff_notes")):
            raise ValueError(f"{name}: invalid game registration")
        label = fields["label"]
        folder = fields.get("task_dir", name.replace("_", "-"))
        prefix = fields.get("prefix", folder + "-")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", folder) or not re.fullmatch(r"[a-z0-9][a-z0-9-]*-", prefix):
            raise ValueError(f"{name}: invalid task directory or prefix")
        for key in (name, label, folder):
            owner = aliases.setdefault(key.casefold(), name)
            if owner != name:
                raise ValueError(f"{name}: benchmark alias {key!r} conflicts with {owner}")
        relative = Path(fields["schema"])
        schema = ROOT / relative
        if (relative.is_absolute() or ".." in relative.parts or not schema.is_relative_to(SOURCES)
                or schema.name != "instance_schema.py"):
            raise ValueError(f"{name}: invalid or missing trusted schema {relative}")
        relative = Path(fields["contract"])
        contract = ROOT / relative
        shared = contract.parent == ROOT / "scripts/benchmark_tools" and re.fullmatch(
            r"[a-z][a-z0-9_]*\.py", contract.name)
        if (relative.is_absolute() or ".." in relative.parts
                or not (shared or contract == schema.with_name("contract.py"))):
            raise ValueError(f"{name}: invalid trusted contract {relative}")
        for other in result.values():
            if schema == other.schema:
                raise ValueError(f"{name}: schema already registered by {other.id}")
        notes = fields.get("cutoff_notes", {})
        if not isinstance(notes, dict) or any(
                not (key in {"standard", "privileged", "realtime"} or key.startswith(prefix))
                or not isinstance(value, str) or not value.strip() for key, value in notes.items()):
            raise ValueError(f"{name}: invalid cutoff_notes")
        result[name] = Benchmark(name, label, folder, prefix, schema, contract, notes)
        if check_files:
            result[name].checked_schema()
            result[name].checked_contract()
    for name, benchmark in result.items():
        prefix = benchmark.prefix
        declared = data["benchmarks"][name].get("parent")
        parents = [other for other in result.values()
                   if other.id != name and prefix.startswith(other.prefix)]
        if parents and (len(parents) != 1 or declared != parents[0].id or prefix == parents[0].prefix):
            raise ValueError(f"{name}: ambiguous task prefix {prefix!r}")
        if declared is not None and not parents:
            raise ValueError(f"{name}: parent must declare the broader prefix")
    return result


# Listing and filtering use identifiers only. An absent optional benchmark
# must not block unrelated jobs. Explicit registry checks remain exhaustive.
_REGISTRY = load_registry(check_files=False)


def list_benchmarks() -> tuple[Benchmark, ...]:
    return tuple(_REGISTRY.values())


def get_benchmark(benchmark_id: str) -> Benchmark:
    if benchmark_id not in _REGISTRY:
        raise ValueError(f"unregistered benchmark: {benchmark_id}")
    return _REGISTRY[benchmark_id]


def get_benchmark_dir(benchmark_id: str) -> Path:
    """Return the benchmark source directory. For frozen exams use task_conventions.task_dir."""
    return get_benchmark(benchmark_id).checked_schema().parent
