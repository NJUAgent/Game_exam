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


def validate(task, config):
    agent = config.get("agent", {})
    expected = policy(task)
    if config.get("steps") or any(agent.get(k) != v for k, v in expected.items()):
        raise ValueError(f"{task.name}: invalid agent network policy")
    compose = (task / "environment/docker-compose.yaml").read_text()
    # Explicit networking on main would exempt it from Harbor's egress sidecar.
    main = re.search(r"(?ms)^  main: *\n(.*?)(?=^  \S|^\S|\Z)", compose)
    if (not main or "    cap_drop: [NET_RAW]\n" not in main[1]
            or re.search(r"(?m)^\s*(network_mode|networks|cap_add|privileged|extends|<<)\s*:", main[1])):
        raise ValueError(f"{task.name}: main must use Harbor egress control")
    sim = re.search(r"(?ms)^  sim:\n(.*?)(?=^  \S|^\S|\Z)", compose)
    if expected["allowed_hosts"] and (not sim or "    networks: [default" not in sim[1]):
        raise ValueError(f"{task.name}: simulator must have its own network namespace")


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

    if config.environment.extra_allowed_hosts or config.verifier.extra_allowed_hosts:
        raise ValueError("Environment and verifier host overrides are not allowed for restricted evaluations")
    for agent in config.agents:
        hosts = agent.extra_allowed_hosts
        check_agent_hosts(hosts)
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
        validate_run(job.config, resolve_connections=True)
        for entry in job.config.tasks:
            if not entry.path:
                raise ValueError("Restricted evaluations require staged local tasks")
            validate(entry.path, tomllib.loads((entry.path / "task.toml").read_text()))

    async def on_job_end(self, job_result):
        pass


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


def _restrict(task, tc):
    path = task / "task.toml"
    path.write_text(tc.set_table_keys(path.read_text(), "agent", policy(task), task.name))
    path = task / "environment/docker-compose.yaml"
    compose = path.read_text()
    if tc.rcb_monitor_inject.is_generated(compose):
        compose = "services:\n  main:\n"
    if "    cap_drop: [NET_RAW]" not in compose:
        compose = compose.replace("  main:\n", "  main:\n    cap_drop: [NET_RAW]\n", 1)
    # Keep private loopback listeners out of the agent namespace. Extra
    # services (e.g. a game executor and server) see only an internal backend.
    services = re.findall(r"^  ([\w-]+): *$", compose.split("\nvolumes:", 1)[0], re.M)
    backend = set(services) - {"main", "sim", "rcb_monitor"}
    if backend:
        compose += "\nnetworks:\n  backend:\n    internal: true\n"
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
