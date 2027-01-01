"""One egress choice per Game Exam run, applied only to Harbor staging copies."""
import os
import re
import tomllib
from contextvars import ContextVar

DOCKER_ENV = "game_docker:GameDockerEnvironment"
_NATIVE_DOCKER = {"docker", "harbor.environments.docker.docker:DockerEnvironment", "game_docker:DockerEnvironment"}
MODES = ("restricted", "public")
MODEL_HOSTS = frozenset({"api.deepseek.com", "api.openai.com", "api.anthropic.com"})

# Installed by GameRecords in Harbor's job context. Child trial tasks inherit
# the same sink, but unrelated jobs and plain Harbor runs do not share it.
phase_records = ContextVar("game_phase_records", default=None)


def game_environment(config):
    """Apply game sealing and phase recording to Harbor's resolved Docker backend."""
    if config is None:
        return DOCKER_ENV
    env = config.environment
    if not env.import_path and env.type is None:
        raise ValueError("Game Exam requires a Harbor environment type or import path")
    spec = env.import_path or env.type.value
    return DOCKER_ENV if spec in _NATIVE_DOCKER else spec


def model_hosts(records, expected_trials):
    """Union of restricted Agent API grants. Public or unknown is not an empty allowlist."""
    agents = [entry.get("agent") for entry in records.values()]
    if (not agents or len(agents) != expected_trials
            or any(not a or a["network_mode"] == "public" for a in agents)):
        return None
    return sorted({h for agent in agents for h in agent["allowed_hosts"] if h != "sim"})


def resolve(mode=None):
    mode = os.environ.get("GAME_NETWORK", "restricted") if mode is None else mode
    if mode not in MODES:
        raise ValueError("GAME_NETWORK / --game-network must be restricted or public")
    return mode


def policy(task):
    from task_conventions import rcb_monitor_inject
    # A service may run a pinned image without a local Dockerfile. Never infer
    # network grants from files or allow arbitrary services in the agent policy.
    compose = (task / "environment/docker-compose.yaml").read_text()
    if "sim" in rcb_monitor_inject.service_names(compose):
        return {"network_mode": "allowlist", "allowed_hosts": ["sim"]}
    return {"network_mode": "no-network", "allowed_hosts": None}


# Isolated bridge mode also removes the gateway address on the host.
_GATEWAY = "com.docker.network.bridge.gateway_mode_ipv4"
PRIVATE = {"internal": True, "driver_opts": {_GATEWAY: "isolated"}}
OFFLINE = {"network_mode": "no-network", "allowed_hosts": None}


def controlled_roles(task):
    """Only a trusted host contract may opt clients into Harbor's egress namespace."""
    import task_conventions as tc
    from game_schemas import load_contract

    benchmark = tc.BENCHMARK_IDS.get(tc.bench_of(task))
    roles = getattr(load_contract(benchmark), "HARBOR_ROLES", frozenset()) if benchmark else frozenset()
    if (not isinstance(roles, frozenset) or roles & {"main", "sim", "rcb_monitor"}
            or any(not isinstance(role, str) or not re.fullmatch("[a-z][a-z0-9_]*", role) for role in roles)):
        raise ValueError("invalid trusted inference service names")
    return roles


def validate_compose(compose, roles=frozenset()):
    """Check actual YAML, including flow syntax and merged keys, before any build."""
    import yaml

    try:
        doc = yaml.safe_load(compose)
    except yaml.YAMLError:
        raise ValueError("malformed restricted Compose configuration") from None
    if not isinstance(doc, dict) or not isinstance(doc.get("services"), dict):
        raise ValueError("missing restricted Compose services")
    services = doc["services"]
    if not roles <= services.keys() or (roles and "sim" not in services):
        raise ValueError("missing registered inference services")
    backend = services.keys() - {"main", "sim", "rcb_monitor"} - roles
    networks = {"default": PRIVATE, **({"backend": PRIVATE} if backend else {})}
    if (doc.keys() - {"services", "networks", "volumes"} or doc.get("networks") != networks
            or any((doc.get("volumes") or {}).values()) or (backend and "sim" not in services)):
        raise ValueError("restricted tasks require trial-local isolated networks and volumes")
    if not {"main", "rcb_monitor"} <= services.keys():
        raise ValueError("missing main or resource monitor")
    # The monitor's host PID access and caps are checked by the generated
    # resource contract. No other service may claim that privilege.
    for name, spec in services.items():
        if (not isinstance(spec, dict) or not re.fullmatch("[a-zA-Z0-9_-]+", str(name))
                or name == "harbor-docker-egress-control-sidecar"):
            raise ValueError("invalid or reserved game service")
        monitor = name == "rcb_monitor"
        expected = None if monitor or name == "main" or name in roles else (
            ["default", "backend"] if name == "sim" and backend else
            ["default"] if name == "sim" else ["backend"])
        forbidden = {"privileged", "ports", "extends", "external_links", "links", "extra_hosts",
                     "dns", "dns_search", "dns_opt", "devices", "volumes_from", "ipc", "sysctls",
                     "container_name", "profiles", "post_start", "pre_stop", "use_api_socket"}
        if not monitor:
            forbidden.update(("pid", "cap_add", "cgroup"))
        if (monitor and (spec.get("cap_add") != ["SYS_PTRACE"] or spec.get("build")
                         or not re.fullmatch(r".+:monitor-[^@]+@sha256:[a-f0-9]{64}", str(spec.get("image"))))):
            raise ValueError("use a pinned generated resource monitor")
        if (forbidden.intersection(spec) or spec.get("networks") != expected
                or spec.get("network_mode") != ("none" if monitor else None)
                or (name == "main" or name in roles) and not {"ALL", "NET_RAW"}.intersection(spec.get("cap_drop", []))):
            raise ValueError(f"{name}: invalid restricted service network or privileges")
        for mount in spec.get("volumes", []):
            if monitor and mount == "./rcb_monitor/limits.json:/opt/rcb_monitor/limits.json:ro":
                continue
            if not isinstance(mount, str) or mount.split(":")[0] not in doc["volumes"]:
                raise ValueError(f"{name}: unexpected host mount")
    return services


def validate(task, config):
    agent, env, verifier = (config.get(k, {}) for k in ("agent", "environment", "verifier"))
    if config.get("steps") or any(agent.get(k) != v for k, v in policy(task).items()):
        raise ValueError(f"{task.name}: invalid agent network policy")
    if (verifier.get("environment_mode") != "separate" or verifier.get("environment")
            or any(row.get(k) != v for row in (env, verifier) for k, v in OFFLINE.items())):
        raise ValueError(f"{task.name}: restricted setup and separate verifier must be offline")
    if (task / "tests/docker-compose.yaml").exists():
        raise ValueError("restricted verifier requires a single offline image")
    return validate_compose((task / "environment/docker-compose.yaml").read_text(), controlled_roles(task))


def check_agent_hosts(hosts):
    if len(hosts) > 1 or not set(hosts) <= MODEL_HOSTS:
        raise ValueError("Only one approved model API host may be added to agent egress")


def inferred_model_host(agent):
    """Freeze only the sandbox endpoint at launch. Never resolve credentials on report replay."""
    if agent.extra_allowed_hosts or not agent.model_name:
        return None
    from harbor.agents.agent_auth_resolution import resolve_agent_model_connection
    from harbor.agents.factory import AgentFactory
    from harbor.agents.installed.base import BaseInstalledAgent
    from harbor.trial.network_policy import inference_endpoint_host

    try:
        if issubclass(AgentFactory.get_agent_class_from_config(agent), BaseInstalledAgent):
            host = inference_endpoint_host(resolve_agent_model_connection(agent).inference_base_url)
            return host if host in MODEL_HOSTS else None
    except Exception:
        # Harbor owns execution errors. Unattributed grants are an evidence gap.
        return None


def validate_run(config, *, resolve_connections=False):
    from harbor.agents.agent_auth_resolution import resolve_agent_model_connection
    from harbor.trial.network_policy import inference_endpoint_host

    env = config.environment
    if (game_environment(config) != DOCKER_ENV or env.extra_docker_compose
            or env.kwargs.get("extra_docker_compose_paths") or env.kwargs.get("enable_ssh")):
        raise ValueError("restricted games require GameDocker without external Compose overrides or SSH")
    if env.force_build:
        raise ValueError("restricted games use prebuilt images, remove --force-build")
    for m in env.mounts or ():
        if (m.get("type") != "image" or not m.get("read_only")
                or not re.fullmatch(r"/[a-zA-Z0-9._/-]+", m["target"]) or ".." in m["target"].split("/")
                or not re.fullmatch(r"[a-zA-Z0-9._/-]*", m.get("image", {}).get("subpath", ""))
                or not re.fullmatch(r"sha256:[a-f0-9]{64}", m.get("source", ""))):
            raise ValueError("restricted games accept only immutable read-only tool image mounts")
    if config.user_agent is not None:
        raise ValueError("restricted games require one model endpoint without an auxiliary user agent")
    if config.environment.extra_allowed_hosts or config.verifier.extra_allowed_hosts:
        raise ValueError("Environment and verifier host overrides are not allowed for restricted evaluations")
    for agent in config.agents:
        hosts = agent.extra_allowed_hosts
        check_agent_hosts(hosts)
        if hosts and (agent.name in ("oracle", "nop") or not agent.model_name):
            raise ValueError("Only model agents can request a model endpoint")
        if not hosts:
            continue  # Harbor infers installed-agent hosts. GameDocker checks the effective policy.
        # Explicit grants disable native inference. A provider slug does not
        # determine the route (e.g. Codex using a custom model provider).
        url = agent.base_url
        if resolve_connections and agent.model_name:
            try:
                url = resolve_agent_model_connection(agent).inference_base_url or url
            except Exception:
                raise ValueError("Cannot resolve the Harbor agent connection. Check its profile and environment.") from None
        if url and inference_endpoint_host(url) not in hosts:
            raise ValueError("Agent API host does not match the model endpoint. "
                             "Remove extra_allowed_hosts to use Harbor inference or correct the host.")


class AgentNetwork:
    """Check the merged Harbor config before any restricted trial runs."""

    async def on_job_start(self, job):
        from harbor.agents.factory import AgentFactory
        from harbor.agents.installed.base import BaseInstalledAgent
        from game_offline import prepare_job, prepared

        validate_run(job.config, resolve_connections=True)
        prepared.set(None)
        if job.config.environment.import_path != DOCKER_ENV:
            raise ValueError("restricted games require the GameDocker environment")
        for agent in job.config.agents:
            if agent.model_name and not issubclass(AgentFactory.get_agent_class_from_config(agent), BaseInstalledAgent):
                raise ValueError("restricted model calls require an installed agent running in the sandbox")
        for entry in job.config.tasks:
            if not entry.path:
                raise ValueError("Restricted evaluations require staged local tasks")
            validate(entry.path, tomllib.loads((entry.path / "task.toml").read_text()))

        prepared.set(await prepare_job(job))

    async def on_job_end(self, job_result):
        from game_offline import prepared
        prepared.set(None)


def stage(source, root, mode=None, *, tamper=False, instruction_target=None):
    """Never modify the source, even when the operator switches back to public."""
    from pathlib import Path
    import shutil
    import stamp_mtimes
    import task_conventions as tc
    from game_instructions import freeze_selection, install_instruction, target

    mode = resolve(mode)
    task = Path(stamp_mtimes.stage(str(source), str(root)))
    config = tc.task_toml(task)
    routed = instruction_target is not None and (
        config["metadata"].get("agent_instructions") or instruction_target.explicit
    )
    # Capture the original body before rewriting the network policy. A generic
    # copy still accepts any Agent using that body. Leave untouched public tasks
    # byte-identical, since their original and staged files already coincide.
    selection = None
    if routed or tamper or mode == "restricted":
        selection = install_instruction(task, config, instruction_target if routed else target(None))
    if selection:
        _stage_player_view(task, selection, tc)
    if tamper:
        shutil.copyfile(tc.REPO_ROOT / "game_first_exam/tests/fixtures/game_tamper.sh", task / "solution/solve.sh")
        tc.normalize(task)
    if mode == "restricted":
        if tc.task_toml(task)["agent"].get("network_mode") == "public":
            _restrict(task, tc)
        else:
            validate(task, tc.task_toml(task))
    elif tc.task_toml(task)["agent"].get("network_mode") != "public":
        raise ValueError("Public runs require the original game source, not a restricted staging copy")
    if selection:
        freeze_selection(task, selection)
    if tamper or mode == "restricted" or selection:
        stamp_mtimes.stamp_tree(str(task), full=True)
    return task


def _stage_player_view(task, selection, tc):
    """A trusted staged Compose file selects the view. Players cannot change it over HTTP."""
    from game_instructions import simulator_view
    kind = selection["agent_type"]
    if kind not in ("direct_llm", "direct_vlm"):
        return
    benchmark = tc.BENCHMARK_IDS.get(tc.bench_of(task))
    if not simulator_view(benchmark, selection):
        return
    if benchmark == "openra_rl":
        # The coding clock ends *before* the nine games. Live control must span
        # the same schedule (9 x 1200 s, plus 1200 s for starts and collection).
        meta = task / "task.toml"
        meta.write_text(tc.set_table_keys(meta.read_text(), "agent", {"timeout_sec": 12000.0}, task.name))
        tc.normalize(task)
    path = task / "environment/docker-compose.yaml"
    text = path.read_text()
    before, marker, after = text.partition("\n  sim:\n")
    section = re.split(r"\n  \S", after, maxsplit=1)[0]
    if not marker or "GAME_DIRECT_VIEW" in text:
        raise ValueError("Missing or ambiguous simulator for direct play")
    key = "    environment:\n"
    if key not in section:
        after = key + after
    path.write_text(before + marker + after.replace(key, key + f"      GAME_DIRECT_VIEW: {kind}\n", 1))


def _restrict(task, tc):
    path = task / "task.toml"
    data = tc.set_table_keys(path.read_text(), "agent", policy(task), task.name)
    path.write_text(tc.set_table_keys(data, "environment", OFFLINE, task.name))
    path = task / "environment/docker-compose.yaml"
    compose = path.read_text()
    if tc.rcb_monitor_inject.is_generated(compose):
        compose = "services:\n  main:\n"
    # An existing drop of ALL is stricter. Never emit a duplicate YAML key.
    main_block = re.split(r"\n  \S", compose.partition("  main:\n")[2], maxsplit=1)[0]
    if "    cap_drop:" not in main_block:
        compose = compose.replace("  main:\n", "  main:\n    cap_drop: [NET_RAW]\n", 1)
    # Keep private loopback listeners out of the agent namespace. Extra
    # services (e.g. a game executor and server) see only an internal backend.
    services = re.findall(r"^  ([\w-]+): *$", compose.split("\nvolumes:", 1)[0], re.M)
    backend = set(services) - {"main", "sim", "rcb_monitor"} - controlled_roles(task)
    compose += "\nnetworks:\n"
    for network in (["default", "backend"] if backend else ["default"]):
        compose += f"  {network}:\n    internal: true\n    driver_opts:\n      {_GATEWAY}: isolated\n"
    for name in sorted(backend | {"sim"}):
        networks = "backend" if name != "sim" else ("default, backend" if backend else "default")
        compose = compose.replace(f"\n  {name}:\n", f"\n  {name}:\n    networks: [{networks}]\n", 1)
    path.write_text(compose)
    tc.normalize(task)
    path = task / "instruction.md"
    text = path.read_text()
    # Egress restrictions do not revoke a privileged task's local simulator access.
    privileged = tc.mode_of(task) == "privileged"
    access = ("You may inspect the installed benchmark code and local simulator state as described above. "
              if privileged else "")
    protected = "private verifier data" if privileged else "hidden state"
    offline = (
        "Work offline using supplied materials, installed tools and the permitted game interface. "
        f"{access}"
        "Do not browse the web, download packages, call external services or obtain solutions, "
        f"walkthroughs, trained policies, {protected} or reference trajectories. "
        "Only the harness may use its configured model API.\n"
    )
    # Preserve task-specific prohibitions even if the source allowed local and online references.
    original = tc.external_paragraph(text)
    if not original:
        raise ValueError(f"{task.name}: missing external material section")
    restrictions = [s for s in re.split(r"(?<=\.)\s+", original)
                    if s.startswith(("Do not ", "Develop your own ", "Save only "))]
    text = text.replace(original, offline.rstrip() + (" " + " ".join(restrictions) if restrictions else ""), 1)
    path.write_text(text.replace(tc._CUTOFF_CLOSE, ""))
    (task / "DIGEST").write_text(tc.digest(task) + "\n")
    validate(task, tc.task_toml(task))
