#!/usr/bin/env python3
"""Build reusable DSH tools before task startup; emit a native Harbor JobConfig."""

import argparse
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "game-exam/dsh-toolchain:0.2.2-rc.1-node24.11.1-acp0.12.1"
NATIVE_IMAGE = "game-exam/dsh-toolchain:0.3.0-rc.4-node24.22.3-headless"


def prebuilt_config(image_id: str, *, native=False) -> dict:
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id):
        raise ValueError("expected an immutable local Docker image ID")
    profile = "deepseek-harness-native.json" if native else "deepseek-harness.json"
    config = json.loads((ROOT / "configs/harbor" / profile).read_text())
    agent = config["agents"][0]
    agent["override_setup_timeout_sec"] = 60
    config["environment"] = {"mounts": [{
        "type": "image", "source": image_id, "target": "/opt/game-exam-dsh",
        "read_only": True, "image": {"subpath": "opt/game-exam-dsh"},
    }]}
    if native:
        # Harbor looks here for pre-installed Node tools in the root game images.
        agent["kwargs"]["skip_install"] = True
        config["environment"]["mounts"].append({
            "type": "image", "source": image_id, "target": "/root/.local/node/bin",
            "read_only": True, "image": {"subpath": "opt/game-exam-dsh/bin"},
        })
        return config
    agent["name"] = "deepseek_harness:PrebuiltDeepSeekHarness"
    agent["kwargs"]["registry_entry"]["distribution"] = {
        "local": {
            "cmd": "/opt/game-exam-dsh/bin/dsh",
            "args": ["acp", "--patch", "/installed-agent/dsh-game.patch.json"],
        }
    }
    return config


def build_native_from_npm(image, context):
    """Prepare a Linux toolchain when Docker Hub cannot serve the Node base."""
    arch = subprocess.check_output(["docker", "version", "--format", "{{.Server.Arch}}"], text=True).strip()
    cpu = {"amd64": "x64", "arm64": "arm64"}.get(arch)
    if not cpu:
        raise ValueError(f"Unsupported Linux toolchain architecture: {arch}")
    agent = json.loads((ROOT / "configs/harbor/deepseek-harness-native.json").read_text())["agents"][0]
    install = ["npm", "install", "--registry=https://registry.npmjs.org", "--prefer-offline",
               "--ignore-scripts", "--no-audit", "--no-fund", "--save-exact"]
    with tempfile.TemporaryDirectory(prefix="game-dsh-") as tmp:
        root = Path(tmp)
        # Only this exact binary package needs the OS override on macOS.
        # Never run its scripts or include the host npm cache in the image.
        package = f"node-linux-{cpu}"
        subprocess.run([*install, "--force", "--prefix", "bootstrap", package + "@24.22.3"],
                       cwd=root, check=True)
        tools = root / "image/opt/game-exam-dsh"
        (tools / "node/bin").mkdir(parents=True)
        (tools / "bin").mkdir()
        shutil.copy2(root / "bootstrap/node_modules" / package / "bin/node", tools / "node/bin/node")
        shutil.copy2(context / "dsh", tools / "bin/dsh")
        (tools / "bin/dsh").chmod(0o755)
        subprocess.run([*install, "--os=linux", "--libc=glibc", f"--cpu={cpu}",
                        "--prefix", "npm", "@deepseek-ai/dsh@" + agent["kwargs"]["version"]],
                       cwd=tools, check=True)
        (root / "image/Dockerfile").write_text("FROM scratch\nCOPY opt/ /opt/\n")
        subprocess.run(["docker", "build", "--tag", image, "."], cwd=root / "image", check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--native", action="store_true", help="use Harbor's built-in headless DSH agent")
    build = parser.add_mutually_exclusive_group()
    build.add_argument("--reuse", action="store_true", help="use a locally prepared toolchain")
    build.add_argument("--from-npm", action="store_true", help="stage Linux binaries using host npm for --native")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--image", help="local image tag; not pushed")
    parser.add_argument("--build-arg", action="append", default=[], help="Docker build options, e.g. HTTPS_PROXY; never pass API keys")
    args = parser.parse_args()
    args.image = args.image or (NATIVE_IMAGE if args.native else IMAGE)
    default = "dsh-native-prebuilt.json" if args.native else "dsh-prebuilt.json"
    args.output = args.output or ROOT / "jobs/prepared" / default
    context = ROOT / "images/agents/deepseek-harness"
    dockerfile = "Dockerfile.native" if args.native else "Dockerfile"
    command = ["docker", "build", "--tag", args.image, "-f", str(context / dockerfile)]
    for value in args.build_arg:
        if any(word in value.split("=", 1)[0].upper() for word in ("KEY", "TOKEN", "SECRET", "PASSWORD")):
            parser.error("credentials must not be passed to image builds")
        command.extend(["--build-arg", value])
    if args.from_npm:
        if not args.native or args.build_arg:
            parser.error("--from-npm requires --native and does not take Docker build arguments")
        build_native_from_npm(args.image, context)
    elif not args.reuse:
        subprocess.run([*command, str(context)], check=True)
    image_id = subprocess.check_output(
        ["docker", "image", "inspect", "--format", "{{.Id}}", args.image], text=True
    ).strip()
    config = prebuilt_config(image_id, native=args.native)
    if args.native:
        version = config["agents"][0]["kwargs"]["version"]
        actual = subprocess.check_output([
            "docker", "run", "--rm", "--network", "none", "--mount",
            f"type=image,source={image_id},target=/opt/game-exam-dsh,image-subpath=opt/game-exam-dsh,readonly",
            "python:3.12.10-slim-bookworm", "/opt/game-exam-dsh/bin/dsh", "--version",
        ], text=True).strip()
        if actual.removeprefix("v") != version:
            parser.error(f"expected DSH {version}, found {actual!r}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(config, indent=2) + "\n")
    print(f"Prepared {image_id}\nHarbor config: {args.output.resolve()}")


if __name__ == "__main__":
    main()
