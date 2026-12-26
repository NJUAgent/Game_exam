"""Opt-in shared simulator images. Only the Dockerfile and pinned images are build inputs."""
import hashlib
import re
import subprocess


def shared_sim(task, config):
    platform = config.get("metadata", {}).get("shared_sim_platform")
    if platform is None:
        return None
    if platform not in ("linux/amd64", "linux/arm64", "native"):
        raise ValueError("unsupported shared simulator platform")
    recipe = (task / "environment/sim/Dockerfile").read_bytes()
    digest = hashlib.sha256(platform.encode() + b"\0" + recipe).hexdigest()
    tag = f"local/game-exam-sim:{digest}"
    compose = (task / "environment/docker-compose.yaml").read_text()
    sim = re.search(r"(?ms)^  sim:\n(.*?)(?=^  \S|^\S|\Z)", compose)
    required = [("image", tag), ("pull_policy", "never")]
    if platform != "native":
        required.append(("platform", platform))
    elif sim and re.search(r"(?m)^    platform:", sim[1]):
        raise ValueError(f"{task.name}: native shared simulator cannot force a platform")
    if not sim or any(f"    {k}: {v}" not in sim[1].splitlines()
                      for k, v in required) or re.search(
                          r"(?m)^    build:", sim[1]):
        raise ValueError(f"{task.name}: shared simulator image binding mismatch")
    return tag, platform, recipe


def prepare_shared_sims(plans, selected):
    built = set()
    for row in selected:
        task, config, _ = plans[row["name"]]
        binding = shared_sim(task, config)
        if not binding:
            continue
        tag, platform, recipe = binding
        if tag in built:
            continue
        built.add(tag)
        if subprocess.run(["docker", "image", "inspect", tag], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode:
            # Empty context prevents task-specific instance or solution files entering the image.
            flags = [] if platform == "native" else ["--platform", platform]
            subprocess.run(["docker", "build", *flags, "-t", tag, "-"],
                           input=recipe, check=True, stdout=subprocess.DEVNULL)
