"""Resolve Game Exam sources and filters. No image builds, job creation or Agent loading."""
import argparse
import fnmatch
from dataclasses import dataclass
from pathlib import Path

MODES = {"--privileged": "privileged", "--privilege": "privileged", "--standard": "standard",
         "--realtime": "realtime"}
NATIVE_SOURCES = {"--config", "--dataset", "--task", "--task-git-url", "--repo", "--diff"}


@dataclass
class Selection:
    suite: dict | None
    rows: list[dict]
    local: dict[str, Path]
    listing: bool
    args: list[str]  # Unconsumed Harbor options, in their original order.

    def preflight(self):
        from game_preflight import preflight_selection, validate_local_tasks
        if self.suite is None:
            return validate_local_tasks([self.local[row["name"]] for row in self.rows])
        return preflight_selection(self.suite, self.rows)


def _parse(argv):
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False, exit_on_error=False)
    parser.add_argument("--game-suite", action="append", default=[])
    for name in ("core", "all"):
        parser.add_argument("--" + name, action="append_const", const=name, dest="sets", default=[])
    for flag, mode in MODES.items():
        parser.add_argument(flag, action="append_const", const=mode, dest="modes", default=[])
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--family", action="append", default=[])
    parser.add_argument("--benchmark", action="append", default=[])
    parser.add_argument("-p", "--path", action="append", default=[])
    parser.add_argument("-i", "--include-task-name", action="append", default=[])
    parser.add_argument("-x", "--exclude-task-name", action="append", default=[])
    parser.add_argument("-l", "--n-tasks", type=int)
    try:
        return parser.parse_known_args(argv)
    except argparse.ArgumentError as exc:
        raise ValueError(str(exc)) from None


def _benchmark_ids(tc, names):
    aliases = {key.lower(): value for label, value in tc.BENCHMARK_IDS.items()
               for key in (label, value, tc.BENCHMARK_DIRS[label])}
    result = set()
    for name in names:
        if name.lower() not in aliases:
            raise ValueError(f"unknown --benchmark {name!r}")
        result.add(aliases[name.lower()])
    return result


def _local_rows(paths):
    from game_exams import load_exam
    local, rows = {}, []
    for path in paths:
        exam = load_exam(path)
        if exam.name in local:
            raise ValueError(f"{exam.name}: duplicate local game task")
        local[exam.name] = exam.path
        rows.append(dict(name=exam.name, family=exam.family, benchmark=exam.benchmark))
    return local, rows


def _filters(opts):
    return opts.game_suite or opts.sets or opts.list or opts.benchmark or opts.family or opts.modes


def _matches_name(name, opts):
    return ((not opts.include_task_name or any(fnmatch.fnmatchcase(name, p) for p in opts.include_task_name))
            and not any(fnmatch.fnmatchcase(name, p) for p in opts.exclude_task_name))


def _check_parent_index(tc, folders, suite, opts):
    """Do not silently omit unpublished tasks from a game directory selection."""
    indexed = {row["name"] for row in suite["tasks"]}
    for folder in folders:
        if not folder.is_dir():
            continue
        for child in folder.iterdir():
            if not _matches_name(child.name, opts):
                continue
            if child.name in indexed and tc.bench_dir(child.name) == folder.name:
                continue
            if (child / "task.toml").is_file() and (not opts.modes or tc.mode_of(child) in opts.modes):
                raise ValueError(f"{child}: task not registered in game suites at this path. "
                                 "Register it or use -p on the individual task")


def _plain_native(opts, rest):
    # In these native forms -p is relative to a remote repository, not a
    # local dataset, even if that path also happens to exist in this checkout.
    if (len(opts.path) == 1 and not Path(opts.path[0]).is_absolute()
            and any(arg.partition("=")[0] in {"--repo", "--task-git-url"} for arg in rest)):
        return not _filters(opts)
    native = any(a.partition("=")[0] in NATIVE_SOURCES or a.startswith(("-c", "-t", "-d")) for a in rest)
    return not _filters(opts) and native and not opts.path


def needs_checkout(argv):
    opts, rest = _parse(argv)
    if _filters(opts):
        return True
    return not _plain_native(opts, rest) and (not opts.path or any(
        (Path(p).expanduser() / "tests/instance.json").is_file() for p in opts.path))


def select(argv, root, *, require_game=False, agent_type=None):
    """Return None for plain Harbor. Explicit paths are identities, never just task names."""
    opts, rest = _parse(argv)
    explicit = opts.game_suite + opts.sets
    filters = _filters(opts)
    if _plain_native(opts, rest) or (opts.path and not filters and root is None):
        if require_game:
            raise ValueError("game options need a game suite or local Game Exam directory")
        return None
    if len(explicit) > 1:
        raise ValueError("select only one of --game-suite, --core or --all")
    if opts.n_tasks is not None and opts.n_tasks <= 0:
        raise ValueError("--n-tasks must be positive")

    import task_conventions as tc
    from game_instructions import declared_for
    from prepare_games import load_suite_index, select_tasks

    paths = []
    for raw in opts.path:
        path = Path(raw).expanduser()
        if not path.is_absolute() and not path.is_dir() and root is not None:
            path = root / path
        paths.append(path.resolve())
    games = [p for p in paths if (p / "task.toml").is_file()
             and tc.task_toml(p).get("metadata", {}).get("robot") in {"game-agent", "grid-agent"}]
    # Harbor treats a non-task -p as a dataset. Only claim our own registered
    # directories; a different dataset with the same basename stays native.
    task_root = tc.GAME_TASKS_DIR.resolve()
    registered = {task_root / folder: tc.BENCHMARK_IDS[label] for label, folder in tc.BENCHMARK_DIRS.items()}
    parents = [p for p in paths if p == task_root or p in registered]
    if paths and not games and not parents and not filters and not require_game:
        return None
    if len(games) + len(parents) != len(paths):
        raise ValueError("run Game Exam paths separately from other sources")
    benchmarks = _benchmark_ids(tc, opts.benchmark)
    if games and not explicit:
        if parents:
            raise ValueError("run individual game tasks separately from game directories")
        local, rows = _local_rows(games)
        suite = None
    else:
        if any(not p.is_dir() for p in paths):
            raise ValueError("a -p directory does not exist")
        if any((p / "task.toml").is_file() and p != tc.task_dir(p.name).resolve() for p in paths):
            raise ValueError("an external task cannot filter a suite. Use -p without a suite for a local copy")
        local = {}
        suite = load_suite_index(explicit[0] if explicit else ("all" if parents else "core"))
        rows = select_tasks(suite, families=opts.family)
        if parents and not games:
            folders = {p: b for p, b in registered.items() if (task_root in parents or p in parents)
                       and (not benchmarks or b in benchmarks)}
            if not explicit:
                _check_parent_index(tc, folders, suite, opts)
            rows = [row for row in rows if row["benchmark"] in folders.values()]

    chosen = []
    for row in rows:
        name = row["name"]
        if (opts.modes and tc.mode_of(Path(name)) not in opts.modes
                or benchmarks and row["benchmark"] not in benchmarks
                or opts.family and row["family"] not in opts.family
                or not _matches_name(name, opts)):
            continue
        if paths or agent_type:
            task = local[name] if local else tc.task_dir(name).resolve()
            if not local and paths and not any(task.is_relative_to(p) for p in paths):
                continue
            if agent_type:
                config = tc.task_toml(task)
                if not isinstance(config.get("metadata"), dict):
                    raise ValueError(f"{task}: missing or invalid task metadata")
                if not declared_for(config, agent_type):
                    continue
        chosen.append(row)
        if len(chosen) == opts.n_tasks:
            break
    if not chosen:
        raise ValueError("no task matches")
    return Selection(suite, chosen, local, opts.list, rest)
