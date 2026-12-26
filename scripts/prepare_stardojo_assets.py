#!/usr/bin/env python3
"""Prepare licensed StarDojo assets and optionally build the local-only simulator input."""

import argparse
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "game_first_exam/benchmarks/stardojo"
ASSET_IMAGE = "localhost/stardojo-assets:1.6.15.24356-smapi4.5.2-mod1.0.1"
MOD_LIBRARIES = (
    "StardojoMod.dll", "StardojoMod.deps.json", "MessagePack.dll", "MessagePack.Annotations.dll",
    "CBOR.dll", "Numbers.dll", "URIUtility.dll", "Microsoft.NET.StringTools.dll",
)
HASHES = {
    "Stardew Valley.dll": "f3e97f01d3fd2b1e6094fc8d2b59950aa6cb9d6cd1bf1b39d72d58edda8aad12",
    "StardewModdingAPI.dll": "d0d40338afce227c7c69af555d7abd4a7077a4c9cf5fe2c2a94ae685cc79d88a",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--dotnet", default="dotnet")
    parser.add_argument("--build-image", action="store_true",
                        help="Build the private assets image on this Docker daemon. Never push it.")
    args = parser.parse_args()
    game, output = args.game.resolve(), args.output.resolve()
    if output.exists() or output.is_relative_to(game):
        parser.error("choose a new destination outside the game directory")
    for name, expected in HASHES.items():
        if hashlib.sha256((game / name).read_bytes()).hexdigest() != expected:
            parser.error(f"unsupported version of {name}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".stardojo-", dir=output.parent) as tmp:
        work = Path(tmp)
        project = shutil.copytree(ROOT / "vendor/StardojoMod", work / "mod")
        subprocess.run([args.dotnet, "build", str(project / "StardojoMod.csproj"), "-c", "Debug",
                        f"-p:GamePath={game}", "-p:EnableModDeploy=false", "-p:EnableModZip=false"], check=True)
        assets = shutil.copytree(game, work / "assets", ignore=shutil.ignore_patterns(
            "Mods", "shared_memory_*", "save-backups", "Saves", "*.log", "steam_autocloud.vdf",
            ".git", ".env*", ".dockerignore", "userdata",
        ))
        mod = assets / "Mods/StarDojoMod"
        mod.mkdir(parents=True)
        shutil.copy2(project / "manifest.json", mod)
        for name in MOD_LIBRARIES:
            shutil.copy2(project / "bin/Debug/net6.0" / name, mod)
        shutil.copy2(ROOT / "vendor/LICENSE", mod / "LICENSE.txt")
        shutil.copy2(ROOT / "vendor/SPIKE-LICENSE", mod / "SPIKE-LICENSE.txt")
        assets.rename(output)
    print(output)
    if args.build_image:
        # Only the sanitized tree is sent to the local builder. No game files
        # enter a task directory, the Agent image, or the offline verifier.
        subprocess.run(["docker", "build", "--network=none", "--pull=false",
                        "-t", ASSET_IMAGE, "-f", "-", str(output)],
                       input=b"FROM scratch\nCOPY . /opt/stardew-assets/\n", check=True)
        print(ASSET_IMAGE)


if __name__ == "__main__":
    main()
