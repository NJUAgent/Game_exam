"""Prepare immutable local images before Harbor starts any restricted trial."""
from contextvars import ContextVar
import json
from pathlib import Path
import re
import subprocess

from harbor.environments.docker.docker import DockerEnvironment
from harbor.environments.docker.utils import default_docker_platform, ensure_docker_image_built
from harbor.models.task.task import Task
from harbor.models.task.verifier_mode import resolve_verifier_environment_definition

from game_network import controlled_roles, validate_compose, _GATEWAY

# Never obtain this plan from a task or from mutable, agent-produced files.
prepared = ContextVar("game_prepared_images", default=None)
SIDECAR = DockerEnvironment._EGRESS_CONTROL_SERVICE_NAME


def docker(*args, timeout=30):
    result = subprocess.run(["docker", *args], text=True, stdout=subprocess.PIPE,
                            stdin=subprocess.DEVNULL, timeout=timeout, check=True)
    return result.stdout.strip()


def image_id(ref):
    try:
        digest = docker("image", "inspect", "--format", "{{.Id}}", ref)
    except subprocess.CalledProcessError:
        raise ValueError(f"Missing local image {ref}. Prepare it before evaluation.") from None
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
        raise ValueError("Docker did not return an immutable local image ID")
    return digest


async def build(directory, platform, service="main", spec=None, timeout=1200):
    """Use Harbor's content cache, platform-aware tags and build locks."""
    spec = spec or {}
    if "image" in spec and "build" not in spec:
        ref = spec["image"]
        if spec.get("pull_policy") != "never" and re.fullmatch(r".+@sha256:[a-f0-9]{64}", ref):
            try:
                return image_id(ref)
            except ValueError:
                docker("pull", "-q", ref, timeout=timeout)
        return image_id(ref)
    recipe = spec.get("build", {})
    if isinstance(recipe, str):
        recipe = {"context": recipe}
    if recipe.keys() - {"context", "dockerfile", "args"}:
        raise ValueError(f"{service}: unsupported offline build options")
    context = (directory / recipe.get("context", ".")).resolve()
    file = (context / recipe.get("dockerfile", "Dockerfile")).resolve()
    if not context.is_relative_to(directory.resolve()) or not file.is_relative_to(context) or not file.is_file():
        raise ValueError(f"{service}: missing or external Docker build context")
    ref = await ensure_docker_image_built(
        docker_name="game-exam/prepared:" + service,
        docker_build_context=context, dockerfile_path=file, build_args=recipe.get("args", {}),
        platform=spec.get("platform", platform), timeout_sec=timeout,
    )
    return image_id(ref)


async def prepare_job(job):
    platform = await default_docker_platform()
    cls = DockerEnvironment
    ctx = cls._EGRESS_CONTROL_SIDECAR_CONTEXT_PATH
    ref = await ensure_docker_image_built(
        docker_name=cls._EGRESS_CONTROL_SIDECAR_DOCKER_NAME, docker_build_context=ctx,
        dockerfile_path=ctx / "Dockerfile", build_args={}, platform=platform,
    )
    sidecar = image_id(ref)
    images = {}
    for entry in job.config.tasks:
        task = Task(entry.path)
        verifier = resolve_verifier_environment_definition(task.config, task.paths)
        directory = task.paths.environment_dir.resolve()
        if not verifier or verifier.directory != task.paths.tests_dir or not verifier.bundled_tests:
            raise ValueError("restricted games require a separate bundled verifier")
        services = validate_compose((directory / "docker-compose.yaml").read_text(), controlled_roles(directory.parent))
        # Let Compose itself resolve native build args (including opt-in license flags).
        if any((s.get("build") or {}).get("args") for s in services.values() if isinstance(s.get("build"), dict)):
            rendered = json.loads(docker("compose", "-f", str(directory / "docker-compose.yaml"),
                                         "config", "--format", "json", "--no-path-resolution"))
            for name, spec in services.items():
                if "build" in spec:
                    spec["build"] = rendered["services"][name]["build"]
        timeout = task.config.environment.build_timeout_sec
        row = {SIDECAR: sidecar}
        for name, spec in services.items():
            row[name] = await build(directory, platform, name, spec, timeout)
        images[directory] = row
        tests = verifier.directory.resolve()
        images[tests] = {SIDECAR: sidecar, "main": await build(tests, platform, "verifier", timeout=timeout)}
    # Multi-seat clients install tools in the player containers, not the coordinator.
    main_images = set()
    for folder, row in images.items():
        if folder.name != "environment":
            continue
        if controlled_roles(folder.parent):
            import task_conventions as tc
            from game_schemas import load_contract
            contract = load_contract(tc.BENCHMARK_IDS[tc.bench_of(folder.parent)])
            contract.check_clients(job.config, row)
        else:
            main_images.add(row["main"])
    if main_images:
        check_tools(job.config, main_images)
    return images


def topology(names, model, roles=frozenset()):
    backend = set(names) - {"main", "sim", SIDECAR, "rcb_monitor"} - roles
    expected = {"main": ["harbor"], SIDECAR: ["default"] + (["model"] if model else [])}
    if "sim" in names:
        expected["sim"] = ["default"] + (["backend"] if backend else [])
    if "rcb_monitor" in names:
        expected["rcb_monitor"] = []
    expected.update({name: ["backend"] for name in backend})
    expected.update({name: ["harbor"] for name in roles})
    return expected


def validate_rendered(compose, images, model, roles=frozenset()):
    """Check the final Compose merge before creating any task service."""
    plan = topology(images, model, roles)
    networks = compose["networks"]
    if set(networks) != set().union(*plan.values()) - {"harbor"} or compose["services"].keys() != images.keys():
        raise ValueError("unexpected service or network after Compose merge")
    for key, spec in networks.items():
        if (spec.get("external") or spec.get("enable_ipv6") or
                key != "model" and (not spec.get("internal")
                                    or spec.get("driver_opts", {}).get(_GATEWAY) != "isolated")):
            raise ValueError("unexpected external network after Compose merge")
    for name, spec in compose["services"].items():
        if (spec.get("image") != images[name] or spec.get("pull_policy") != "never"
                or spec.get("privileged") or spec.get("ports")):
            raise ValueError(f"{name}: unprepared image or host access")
        mode = spec.get("network_mode")
        if name == "main" or name in roles:
            valid = mode == f"service:{SIDECAR}" and bool({"ALL", "NET_RAW"}.intersection(spec.get("cap_drop", [])))
        elif name == "rcb_monitor":
            valid = mode == "none"
        else:
            valid = not mode and set(spec.get("networks", {})) == set(plan[name])
        if not valid:
            raise ValueError(f"{name}: unexpected network after Compose merge")


def verify_isolation(task, evidence, policy):
    """Check both recorded projects against the frozen task, including the separate grader."""
    from task_conventions import rcb_monitor_inject

    if not isinstance(evidence, dict) or set(evidence) != {"agent", "verifier"}:
        return False
    services = rcb_monitor_inject.service_names((task / "environment/docker-compose.yaml").read_text())
    model = bool(set(policy["allowed_hosts"]) - {"sim"})
    denied = {"network_mode": "no-network", "allowed_hosts": []}
    seen = set()
    for role, expected in (("agent", topology(services, model, controlled_roles(task))), ("verifier", topology([], False))):
        record = evidence[role]
        if not isinstance(record, dict) or record.get("baseline") != "no-network":
            return False
        sequence = [denied, policy, denied] if role == "agent" and policy != denied else [denied]
        if record.get("policy_sequence") != sequence:
            return False
        bridges, rows = record.get("bridges"), record.get("services")
        required = set().union(*expected.values()) - {"harbor"}
        if (not isinstance(bridges, dict) or set(bridges) != required
                or not isinstance(rows, dict) or rows.keys() != expected.keys()):
            return False
        for uid in bridges.values():
            if not isinstance(uid, str) or not re.fullmatch("[a-f0-9]{64}", uid) or uid in seen:
                return False
            seen.add(uid)
        for name, links in expected.items():
            row = rows[name]
            if (not isinstance(row, dict) or row.get("networks") != links
                    or not re.fullmatch("sha256:[a-f0-9]{64}", str(row.get("image_id")))):
                return False
    return True


def audit(project, images, model, roles=frozenset()):
    """Inspect only this project's topology and image IDs, never credentials or container commands."""
    ids = docker("ps", "-q", "--filter", f"label=com.docker.compose.project={project}").split()
    if not ids:
        raise RuntimeError("missing restricted project")
    fmt = ('[{{json (index .Config.Labels "com.docker.compose.service")}},{{json .Id}},'
           '{{json .Image}},{{json .HostConfig.NetworkMode}},{{json .NetworkSettings.Networks}},'
           '{{json .HostConfig.PortBindings}},{{json .HostConfig.Privileged}}]')
    rows = {}
    for line in docker("container", "inspect", "--format", fmt, *ids).splitlines():
        service, cid, image, mode, networks, ports, privileged = json.loads(line)
        if service in rows or images.get(service) != image or ports or privileged:
            raise RuntimeError(f"{service}: unexpected service, image or host access")
        rows[service] = (cid, mode, networks or {})
    if rows.keys() != images.keys():
        raise RuntimeError("incomplete restricted service set")
    expected = topology(images, model, roles)
    required = set().union(*expected.values()) - {"harbor"}
    names = {f"{project}_{key}": key for key in sorted(required)}
    fmt = '[{{json .Name}},{{json .Id}},{{json .Internal}},{{json .Options}},{{json .EnableIPv6}}]'
    bridges = {}
    for line in docker("network", "inspect", "--format", fmt, *names).splitlines():
        name, uid, internal, opts, ipv6 = json.loads(line)
        key = names[name]
        if ipv6 or internal != (key != "model") or internal and (opts or {}).get(_GATEWAY) != "isolated":
            raise RuntimeError(f"{key}: unexpected bridge policy")
        bridges[key] = uid
    services = {}
    for name, (cid, mode, networks) in rows.items():
        links = expected[name]
        if name == "main" or name in roles:
            if mode != f"container:{rows[SIDECAR][0]}":
                raise RuntimeError(f"{name} is not controlled by Harbor")
        elif name == "rcb_monitor":
            if mode != "none":
                raise RuntimeError("monitor has network access")
        else:
            if ({k: v["NetworkID"] for k, v in networks.items()}
                    != {f"{project}_{k}": bridges[k] for k in links}):
                raise RuntimeError(f"{name}: unexpected network attachment")
        services[name] = {"image_id": images[name], "networks": links}
    return {"bridges": bridges, "services": services, "baseline": "no-network"}


# Installed CLI agents use Harbor's native skip_install. Keep the model, tools,
# credentials and decision loop in the original agent profile.
TOOLS = {
    "deepseek-harness": ("/root/.local/node/bin/dsh", "0.3.0-rc.4"),
    "codex": ("codex", "0.167.1"),
    "claude-code": ("/root/.local/bin/claude", "2.1.325"),
}


def agent_flags(config):
    """Resolve read-only tools before Harbor writes the native config and lock."""
    from game_agent_config import effective_agent_id
    from prepare_dsh_image import NATIVE_IMAGE, prebuilt_config

    if not config:
        return []
    names = {effective_agent_id(agent) for agent in config.agents}
    if not names.intersection(TOOLS):
        return []
    if len(names) != 1:
        raise ValueError("Run agents with different toolchains as separate restricted jobs")
    name = names.pop()
    flags = ["--ak", "skip_install=true"]
    if name == "codex" or config.environment.mounts:
        return flags
    if name == "deepseek-harness":
        mounts = prebuilt_config(image_id(NATIVE_IMAGE))["environment"]["mounts"]
    else:
        version = config.agents[0].kwargs.get("version") or TOOLS[name][1]
        mounts = [dict(type="image", source=image_id(f"game-exam/claude-code:{version}"),
                       target="/root/.local/bin", read_only=True, image={"subpath": "tools/bin"})]
    return [*flags, "--mounts", json.dumps(mounts)]


def check_tools(config, main_images):
    """Detect a missing/mismatched CLI offline, before an agent receives its credentials."""
    from game_agent_config import effective_agent_id
    mounts = []
    for m in config.environment.mounts or ():
        ref = image_id(m["source"])
        mount = f"type=image,source={ref},target={m['target']},readonly"
        if subpath := m.get("image", {}).get("subpath"):
            mount += ",image-subpath=" + subpath
        mounts.extend(["--mount", mount])
    for agent in config.agents:
        name = effective_agent_id(agent)
        if name not in TOOLS:
            continue
        if agent.kwargs.get("skip_install") is not True:
            raise ValueError(f"{name}: restricted mode requires skip_install=true")
        executable, version = TOOLS[name]
        version = agent.kwargs.get("version") or version
        for ref in main_images:
            try:
                value = docker("run", "--pull=never", "--rm", "--network=none", *mounts,
                               "--entrypoint", executable, ref, "--version")
            except subprocess.CalledProcessError:
                raise ValueError(f"{name}: unavailable in prepared image {ref}") from None
            if not re.search(r"(?<![\w.-])v?" + re.escape(version) + r"(?![\w.-])", value):
                raise ValueError(f"{name}: expected {version}, got {value!r}")
