#!/usr/bin/env python3
"""Game Exam on native Harbor 0.31.0.

  harbor run --game-suite minihack-balrog --standard --list
  harbor run --game-suite minihack --standard --family room -a oracle
  harbor run --game-suite minihack --for-agent-type coding --list
  harbor run --game-suite minihack --standard --family room -a codex --show-instruction
  harbor run --game-suite crafter --realtime -c configs/harbor/codex-deepseek.json

--game-suite chooses frozen game tasks; --standard/--privileged/--realtime,
--benchmark, --family, -i/-x, -p and -l filter the selection. --list checks the suite index
without running. --core (default) selects the core game suite; --all selects
all frozen game tasks. Local -p game paths use the same staging policy.
Prebuilt -c configurations retain their prepared task policies.
--game-network restricted|public overrides GAME_NETWORK (default restricted). Agent/model/options use
Harbor's native configuration. --game-agent-type overrides the prompt category for this run.
--for-agent-type filters explicitly targeted exams. --show-instruction previews the staged
task prompt with Harbor extras, before Agent templates. --dry-run and --print-config
use temporary task paths without pulling or building game images.
"""
import json, os, re, shutil, subprocess, sys, tempfile, uuid
from contextlib import nullcontext
from pathlib import Path

# --- the task tree: where the tasks and their scripts/ come from -------------------------------------------
REPO_URL = "https://github.com/NJUAgent/Game_exam.git"
_ROOT: list[Path] = []


def is_tree(d: Path) -> bool:
    return (d / "configs/game_benchmarks.toml").is_file() and (d / "game_first_exam/tasks").is_dir() and (d / "scripts/task_conventions.py").is_file()


def cache_dir() -> Path:
    from importlib.metadata import PackageNotFoundError, version
    try:
        ver = version("game-exam")
    except PackageNotFoundError:
        ver = "main"
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "game-exam" / ver


_PEP440 = re.compile(r"v?(?:(?P<epoch>\d+)!)?(?P<release>\d+(?:\.\d+)*)"
                     r"(?:[-_.]?(?P<pre_l>alpha|a|beta|b|preview|pre|c|rc)[-_.]?(?P<pre_n>\d*))?"
                     r"(?P<post>-(?P<post_n1>\d+)|[-_.]?(?:post|rev|r)[-_.]?(?P<post_n2>\d*))?"
                     r"(?P<dev>[-_.]?dev[-_.]?(?P<dev_n>\d*))?(?:\+(?P<local>[a-z0-9]+(?:[-_.][a-z0-9]+)*))?")
_PRE = {"alpha": "a", "a": "a", "beta": "b", "b": "b", "c": "rc", "rc": "rc", "pre": "rc", "preview": "rc"}


def version_key(v: str):
    """A version string after PEP 440 normalization (standard library only), as a comparable key: `1.0.0-preview`,
    `v1.0.0rc0` and `1.0.0rc0` give the same key; None when v is no PEP 440 version."""
    m = _PEP440.fullmatch(v.strip().lower())
    if not m:
        return None
    g = m.groupdict()
    release = [int(x) for x in g["release"].split(".")]
    while len(release) > 1 and release[-1] == 0:          # 1.0 == 1.0.0
        release.pop()
    return (int(g["epoch"] or 0), tuple(release),
            (_PRE[g["pre_l"]], int(g["pre_n"] or 0)) if g["pre_l"] else None,
            int(g["post_n1"] or g["post_n2"] or 0) if g["post"] else None,
            int(g["dev_n"] or 0) if g["dev"] else None,
            re.sub(r"[-_]", ".", g["local"]) if g["local"] else None)


def release_tag(version: str, tags) -> str | None:
    """The tag among tags (names, without refs/tags/) whose PEP 440 normalized version equals version's: the release tag
    is v<pyproject version> as written (e.g. v1.0.0-preview), the installed version its normalized form (1.0.0rc0)."""
    key = version_key(version)
    if key is None:
        return None
    hits = sorted(t for t in tags if version_key(t) == key)
    return next((t for t in hits if t == f"v{version}"), hits[0] if hits else None)


def cached_clone(d: Path) -> Path:
    """`git clone --depth 1` of the release tag of version d.name (the tag whose PEP 440 normalized version equals it,
    release_tag; main when there is no such tag) into d, once; SystemExit(2) on failure."""
    try:
        r = subprocess.run(["git", "ls-remote", "--tags", REPO_URL], capture_output=True, text=True)
    except FileNotFoundError:
        print("efe: the tasks need git (no clone here, no EFE_ROOT)", file=sys.stderr); raise SystemExit(2)
    if r.returncode:
        print(f"efe: cannot reach {REPO_URL} (git ls-remote exit {r.returncode}); clone it and run from there, or set "
              "EFE_ROOT", file=sys.stderr); raise SystemExit(2)
    tags = {ln.split("refs/tags/", 1)[1].removesuffix("^{}") for ln in r.stdout.splitlines() if "refs/tags/" in ln}
    tag = "main" if d.name == "main" else release_tag(d.name, tags)
    if tag is None:
        print(f"efe: {REPO_URL} has no release tag for version {d.name}: using main instead (delete {d} to clone again "
              "later)", file=sys.stderr)
        tag = "main"
    print(f"efe: no clone here and no EFE_ROOT: cloning the tasks ({tag}) into {d}, once", file=sys.stderr)
    d.parent.mkdir(parents=True, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=f".{d.name}-", dir=d.parent)
    try:
        if subprocess.run(["git", "clone", "--depth", "1", "--branch", tag, REPO_URL, tmp]).returncode:
            print(f"efe: git clone of {tag} failed", file=sys.stderr); raise SystemExit(2)
        if not is_tree(d):                                  # else another run made it meanwhile
            try:
                os.rename(tmp, d)
            except OSError as e:
                print(f"efe: cannot place the clone at {d} ({e}); remove {d} and run again", file=sys.stderr)
                raise SystemExit(2)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return d


def find_root(clone: bool = True) -> Path | None:
    """The task tree: $EFE_ROOT; else the checkout that contains the working directory; else the checkout this file is in
    (`uv tool install -e .`); else the cached clone (made here on first use when clone; None when not)."""
    if _ROOT:
        return _ROOT[0]
    cwd = Path.cwd().resolve()
    if os.environ.get("EFE_ROOT"):
        d = Path(os.environ["EFE_ROOT"]).expanduser().resolve()
        if not is_tree(d):
            print(f"EFE_ROOT={d}: not a checkout of {REPO_URL}", file=sys.stderr); raise SystemExit(2)
    else:
        d = next((p for p in (cwd, *cwd.parents, Path(__file__).resolve().parents[1], cache_dir()) if is_tree(p)), None)
        if d is None and clone:
            d = cached_clone(cache_dir())
    if d is not None:
        _ROOT.append(d)
    return d


class _Scripts:
    """The task tree's own scripts/<name>.py (task_conventions, stamp_mtimes), imported on first use."""
    def __init__(self, name: str):
        self._name = name

    def __getattr__(self, attr: str):
        import importlib
        d = str(find_root() / "scripts")
        if d not in sys.path:
            sys.path.insert(0, d)
        return getattr(importlib.import_module(self._name), attr)


DATASET = ("game-exam", "efe")


def qualified(ref: str) -> str:
    """A Docker Hub short name with its registry: alpine:3 -> docker.io/library/alpine:3, a/b -> docker.io/a/b; a ref
    that names its registry (a first component with a dot or a port, or localhost) is unchanged."""
    name = ref.split("@", 1)[0]
    first, slash, _ = name.partition("/")
    if slash and ("." in first or ":" in first or first == "localhost"):
        return ref
    return ("docker.io/" if slash else "docker.io/library/") + ref


def engine_of(argv: list[str]) -> str | None:
    """The container engine of a `harbor run` command line: docker (no -e, or -e docker), podman (-e podman), None for
    any other environment (a cloud sandbox, a custom class)."""
    env, it = "docker", iter(argv)
    for a in it:
        if a in ("-e", "--env"):
            env = next(it, "")
        elif a.startswith("--env="):
            env = a.split("=", 1)[1]
    return env if env in ("docker", "podman") else None


def short_name_images(engine: str) -> list[str]:
    """The images Harbor 0.31 pulls by a short name before a trial whose task restricts egress (`network_mode =
    "allowlist"`, every task's default): the kernel probe's alpine (docker and podman: `container run` with a 30 s timeout,
    and a slow pull is taken for "allowlist unsupported" for the whole job) and, on podman, the egress sidecar's base
    image (its Dockerfile's FROM; podman's enforcing short-name mode refuses a short name without a terminal, unless the
    image is already in its store). Read from the installed Harbor; [] if it has neither."""
    try:
        from harbor.environments.docker import EGRESS_CONTROL_SIDECAR_CONTEXT_PATH as ctx
        from harbor.environments.docker.docker import DockerEnvironment
    except Exception:
        return []
    refs = [r for r in [getattr(DockerEnvironment, "_EGRESS_CONTROL_KERNEL_PROBE_IMAGE", None)] if r]
    if engine == "podman":
        try:
            lines = (Path(ctx) / "Dockerfile").read_text().splitlines()
        except OSError:
            lines = []
        for ln in lines:
            w = [x for x in ln.split() if not x.startswith("--")]   # FROM [--platform=...] <image> [AS <stage>]
            if len(w) > 1 and w[0].upper() == "FROM" and w[1] != "scratch" and "$" not in w[1]:
                refs.append(w[1])
    return [qualified(r) for r in refs]


def prepull(engine: str | None, refs: list[str] | None = None, run=subprocess.run) -> list[str]:
    """Pull each of `refs` (default: short_name_images(engine)) that the engine does not have, by its full name, quietly
    (one line per pull). Returns the refs it could not pull; Harbor then reports its own error."""
    if engine is None or not shutil.which(engine):
        return []
    failed = []
    for ref in short_name_images(engine) if refs is None else refs:
        try:
            if run([engine, "image", "inspect", ref], capture_output=True, timeout=60).returncode == 0:
                continue
            print(f"pulling {ref} (Harbor's egress allowlist)", file=sys.stderr)
            if run([engine, "pull", "-q", ref], capture_output=True, timeout=900, stdin=subprocess.DEVNULL).returncode:
                failed.append(ref)
        except (OSError, subprocess.SubprocessError):
            failed.append(ref)
    for ref in failed:
        print(f"could not pull {ref} (`{engine} pull {ref}` tells why)", file=sys.stderr)
    return failed


def harbor(args: list[str], app=None) -> int:
    if app is None:
        from harbor.cli import main as hm
        app = getattr(hm.app, "__wrapped_app__", hm.app)
    previous = sys.argv
    try:
        sys.argv = ["harbor", *args]
        return app() or 0
    finally:
        sys.argv = previous


def load_env() -> None:
    """The working directory's and the clone's .env (cp .env.example .env) into the environment: their non-empty keys
    the shell does not set (no clone is made for it)."""
    from dotenv import dotenv_values
    root = find_root(clone=False)
    for f in dict.fromkeys([Path.cwd() / ".env", *([root / ".env"] if root else [])]):
        for k, v in dotenv_values(f).items() if f.is_file() else ():
            if v and not v.startswith("#") and k not in os.environ:   # `KEY=   # note`: dotenv reads the note as the value
                os.environ[k] = v


def dataset_sets(argv: list[str]) -> list[str] | None:
    """argv with -d game-exam[@core|@all] turned into --core / --all; None: an unknown version."""
    out, it = [], iter(argv)
    for a in it:
        v = a.split("=", 1)[1] if a.startswith("--dataset=") else next(it, "") if a in ("-d", "--dataset") else None
        name, _, ver = (v or "").partition("@")
        if v is None or name not in DATASET:
            out += [a] if v is None or a.startswith("--dataset=") else [a, v]
        elif ver in ("", "core", "all"):
            out.append("--" + (ver or "core"))
        else:
            print(f"-d {v}: the versions are {name}@core and {name}@all", file=sys.stderr)
            return None
    return out


def _network_option(argv):
    import game_network
    rest, choices = [], []
    it = iter(argv)
    for a in it:
        if a == "--game-network":
            choices.append(next(it, ""))
        elif a.startswith("--game-network="):
            choices.append(a.partition("=")[2])
        else:
            rest.append(a)
    if len(choices) > 1:
        raise ValueError("select --game-network once")
    return rest, game_network.resolve(choices[0] if choices else None), bool(choices)


def _validate_game_agent_flags(args):
    # Harbor 0.31 only consumes --model when building new agents with
    # --agent (or the Hub-only --official-config). Never silently run a
    # local profile's old model. Harbor still owns all merging and defaults.
    flags = {arg.partition("=")[0] for arg in args}
    model = "--model" in flags or any(arg.startswith("-m") for arg in args)
    agent = flags & {"--agent", "--agent-import-path", "--official-config"} or any(
        arg.startswith("-a") for arg in args
    )
    if model and not agent:
        raise ValueError("Harbor 0.31 ignores --model without --agent. Set model_name in the "
                         "profile to keep its settings, or select a new agent with -a and -m.")


def _instruction_options(argv):
    args, options = [], {}
    it = iter(argv)
    for arg in it:
        key, eq, value = arg.partition("=")
        if key in ("--for-agent-type", "--game-agent-type", "--show-instruction"):
            if key in options:
                raise ValueError(f"select {key} once")
            if key == "--show-instruction":
                if eq:
                    raise ValueError(f"{key} takes no value")
                options[key] = True
            else:
                options[key] = _Scripts("game_instructions").check_type(value if eq else next(it, ""))
        else:
            args.append(arg)
    return args, options


def _instruction_target(config, options, exams):
    from game_agent_config import agent_identity, effective_agent_id
    from game_instructions import DEFAULT, select_instruction, target, validate_target

    override = options.get("--game-agent-type")
    choices = ({target(effective_agent_id(a), override, kwargs=a.kwargs) for a in config.agents}
               if config else {target(agent_identity(None), override)})
    if not (override or options.get("--show-instruction") or any(who.binding for who in choices)):
        routed = [e for e in exams if e.agent_instructions]
        if not routed:
            return None
        if len(choices) > 1 and all(select_instruction(e.config, who)[1] == DEFAULT
                                    for who in choices for e in routed):
            return target(None)
    if len(choices) != 1:
        raise ValueError("Instruction selection requires one Harbor agent identity and instruction type")
    who = choices.pop()
    for exam in exams:
        validate_target(exam, who)
        if override and getattr(exam, "benchmark", None):
            from game_instructions import declared_for
            from game_schemas import load_contract
            if (getattr(load_contract(exam.benchmark), "REQUIRE_DECLARED_TYPE", False)
                    and not declared_for(exam.config, who.agent_type)):
                raise ValueError(f"{exam.name}: unsupported agent type {who.agent_type}")
    return who


def _preview_instructions(exams, who, network, config):
    import game_network
    from game_instructions import select_instruction
    from harbor.models.task.task import Task
    with tempfile.TemporaryDirectory() as tmp:
        for exam in exams:
            reason, source = select_instruction(exam.config, who)
            task = game_network.stage(exam.path, Path(tmp), network, instruction_target=who)
            prompt = Task(task, extra_instruction_paths=config.extra_instruction_paths if config else None,
                          extra_instructions=config.extra_instructions if config else None).instruction
            print(f"{exam.name} · agent={who.agent_id} · type={who.agent_type or 'undeclared'} "
                  f"· {source} ({reason}) · network={network} · Harbor task instruction")
            print(prompt)


def _guards(network, who):
    args = ["--plugin", "game_network:AgentNetwork"] if network == "restricted" else []
    if who is not None:
        args += ["--plugin", "game_instructions:InstructionGuard"]
    return args


def _preview_run(args, app):
    import game_run_status
    if game_run_status.requested(args):
        import asyncio
        from game_agent_config import local_config
        from game_harbor import report_inputs
        # Harbor skips job plugins on previews, including preassembled -c jobs.
        with local_config(args) as config:
            asyncio.run(report_inputs(config, preview=True))
    return harbor(["run", *args], app)


def _launch(args, app, *, expected=None):
    """Harbor owns execution. Only check the requested game plugins after native success."""
    import game_job_guard
    import game_run_status
    if expected is None and not game_run_status.requested(args):
        return harbor(["run", *args], app)
    guard = game_job_guard.expect_tasks(expected) if expected is not None else nullcontext()
    with guard as job, game_run_status.observe_reports() as reports:
        if job is not None:
            args = ["--plugin", game_job_guard.PLUGIN, *args]
        try:
            code = harbor(["run", *args], app)
        except SystemExit as exc:  # Typer exits even on success.
            if exc.code not in (0, None):
                raise
            code = 0
        if code:
            return code
        if job is not None and not job.finished:
            print("Harbor did not complete the selected Game Exam job", file=sys.stderr)
            return 1
        if game_run_status.requested(args) or reports:
            if job is not None and reports != [job.job_dir]:
                print("GameRecords did not observe the selected Harbor job", file=sys.stderr)
                return 1
            return game_run_status.check_report(reports)
        return 0


def _stage(selection, plans, output, network, who, *, build_images):
    """Keep native -p for one local task. Harbor accepts multiple paths via config.tasks."""
    if selection.suite is not None:
        from prepare_games import prepare
        cfg = prepare(selection.suite, plans, selection.rows, output, network=network,
                      instruction_target=who, build_images=build_images)
        return ["-c", str(cfg)], json.loads(cfg.read_text())["tasks"]
    import game_network
    if build_images:
        from prepare_games import prepare_images
        prepare_images(None, plans, selection.rows)
    paths = [game_network.stage(e.path, output.with_suffix(".tasks"), network, instruction_target=who)
             for e in plans.values()]
    if len(paths) == 1:
        return ["-p", str(paths[0])], paths
    output.write_text(json.dumps({"schema_version": 2, "tasks": [{"path": str(p)} for p in paths]}))
    return ["-c", str(output)], paths


def _exam_plugins(args, benchmarks):
    """A trusted contract may require a job hook, including for prepared jobs."""
    from game_schemas import load_contract
    result = list(args)
    for name in sorted(set(benchmarks)):
        hook = getattr(load_contract(name), "job_plugin", None)
        plugin = hook() if hook else None
        if plugin and plugin not in result and "--plugin=" + plugin not in result:
            result.extend(["--plugin", plugin])
    return result


def _run_selected(selection, instructions, network, app):
    import game_network
    import game_run_status
    from game_agent_config import validate_game_sources
    args = selection.args
    _validate_game_agent_flags(args)
    preview = bool({"--dry-run", "--print-config"} & set(args))
    launch = not (selection.listing or instructions.get("--show-instruction") or preview)
    config = validate_game_sources(args, restricted_launch=launch and network == "restricted")
    print(f"{len(selection.rows)} task(s) of "
          f"{selection.suite['name'] if selection.suite else 'local Game Exam'}", file=sys.stderr)
    if selection.listing:
        if instructions.get("--show-instruction"):
            raise ValueError("use --list or --show-instruction separately")
        print("\n".join(row["name"] for row in selection.rows))
        return 0

    reporting = game_run_status.requested(args)
    if reporting:
        game_run_status.validate_request(config, (Path(row["name"]) for row in selection.rows))
    plans = selection.preflight()
    who = _instruction_target(config, instructions, plans.values())
    if instructions.get("--show-instruction"):
        _preview_instructions(plans.values(), who, network, config)
        return 0
    if preview and network == "restricted" and config is not None and not reporting:
        game_network.validate_run(config)
    backend = game_network.game_environment(config)
    if not preview:
        if network == "restricted":
            from game_offline import agent_flags
            args = [*args, *agent_flags(config)]
        missing = prepull({game_network.DOCKER_ENV: "docker", "podman": "podman"}.get(backend))
        if network == "restricted" and missing:
            raise ValueError("Cannot prepare Harbor egress probe images")
    # Real jobs retain their copies for lock.json. Preview paths are deliberately ephemeral.
    directory = tempfile.TemporaryDirectory() if preview else nullcontext(find_root() / "jobs/prepared")
    with directory as parent:
        output = Path(parent) / f"games-{uuid.uuid4().hex}.json"
        source, expected = _stage(selection, plans, output, network, who, build_images=not preview)
        print(f"Game network: {network}", file=sys.stderr)
        # Reapply Harbor's effective choice after the staging config and all
        # operator layers. A single final --env also clears a stale import_path.
        args = _exam_plugins(args, (e.benchmark for e in plans.values()))
        args = [*source, *_guards(network, who), *args, "--env", backend]
        if preview:
            return _preview_run(args, app)
        return _launch(args, app, expected=expected)


def _prepared_game(args):
    """Recognize prepare_games.py JSON without invoking the CLI on unrelated jobs."""
    import game_network
    for idx, flag in enumerate(args):
        path = (args[idx + 1] if flag in ("-c", "--config") and idx + 1 < len(args)
                else flag.partition("=")[2] if flag.startswith(("-c=", "--config=")) else "")
        if not path or not path.endswith(".json") or not Path(path).is_file():
            continue
        try:
            data = json.loads(Path(path).read_bytes())
        except (ValueError, OSError):
            continue
        if (isinstance(data, dict) and data.get("tasks") and isinstance(data.get("environment"), dict)
                and data["environment"].get("import_path") == game_network.DOCKER_ENV):
            return True
    return False


def run(argv: list[str], app=None) -> int:
    """Route game selectors and keep plain Harbor sources under Harbor's control."""
    argv = dataset_sets(argv)
    if argv is None:
        return 2
    load_env()
    if {"-h", "--help"} & set(argv):
        print(__doc__)
        return harbor(["run", "--help"], app)
    try:
        argv, network, explicit = _network_option(argv)
        argv, instructions = _instruction_options(argv)
        root = find_root(clone=False)
        if root is None:
            # Only fetch a tree when this is a game selection, never for a native job.
            from game_selection import needs_checkout
            if needs_checkout(argv):
                root = find_root()
        if root is not None and str(root / "scripts") not in sys.path:
            sys.path.insert(0, str(root / "scripts"))
        from game_selection import select
        selection = select(argv, root, require_game=explicit or bool(instructions),
                           agent_type=instructions.get("--for-agent-type"))
        if selection is not None:
            return _run_selected(selection, instructions, network, app)
        import game_run_status
        if game_run_status.requested(argv):
            _validate_game_agent_flags(argv)
        if {"--print-config", "--dry-run"} & set(argv):
            return _preview_run(argv, app)
        # Also cover a previously prepared Game Exam job. Do not reinterpret
        # unrelated native Harbor configurations or re-stage their sources.
        restricted_prepared = False
        if _prepared_game(argv):
            import game_network
            from game_agent_config import local_config
            from game_offline import agent_flags
            from task_conventions import task_toml
            with local_config(argv) as config:
                argv = _exam_plugins(argv, (task_toml(t.path)["metadata"]["simulator"]
                                            for t in config.tasks if t.path))
                if any(t.path and task_toml(t.path)["agent"].get("network_mode") != "public"
                       for t in config.tasks):
                    game_network.validate_run(config)
                    if config.environment.import_path != game_network.DOCKER_ENV:
                        raise ValueError("restricted prepared games cannot override GameDocker")
                    restricted_prepared = True
                    argv = [*argv, *agent_flags(config)]
                    if "game_network:AgentNetwork" not in argv and "--plugin=game_network:AgentNetwork" not in argv:
                        argv.extend(["--plugin", "game_network:AgentNetwork"])
        missing = prepull("docker" if restricted_prepared else engine_of(argv))
        if restricted_prepared and missing:
            raise ValueError("Cannot prepare Harbor egress probe images")
        return _launch(argv, app)
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


def main() -> int:
    """The `efe` command: `efe run ...` = `harbor run ...` above, `efe` alone prints this help."""
    argv = sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.replace("harbor run", "efe run")); return 0
    return run(argv[1:]) if argv[0] == "run" else harbor(argv)


if __name__ == "__main__":
    sys.exit(main())
