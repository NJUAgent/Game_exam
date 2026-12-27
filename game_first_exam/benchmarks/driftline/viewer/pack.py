"""Produce the offline WebGL bundle from a clean, pinned Driftline checkout."""

import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()
out = Path(sys.argv[2]).resolve()
if (
    subprocess.check_output(
        ["git", "-C", str(root), "rev-parse", "HEAD"], text=True
    ).strip()
    != "efeedc54cfc58c968c4d9ada6fef8aacdbcb690f"
):
    raise ValueError("wrong upstream version")
if (
    json.loads((Path(os.environ["NODE_PATH"]) / "three/package.json").read_text())[
        "version"
    ]
    != "0.186.1"
):
    raise ValueError("wrong Three.js version")
if subprocess.check_output(["esbuild", "--version"], text=True).strip() != "0.25.12":
    raise ValueError("wrong bundler version")
web = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as temp:
    tmp = Path(temp)
    shutil.copytree(root / "src", tmp / "src")

    def data(path, mime="model/gltf-binary"):
        return (
            "data:"
            + mime
            + ";base64,"
            + base64.b64encode((root / path).read_bytes()).decode()
        )

    def js(obj):
        return json.dumps(obj, separators=(",", ":"))

    for f in (tmp / "src").rglob("*.ts"):
        text = f.read_text().replace("'three/webgpu'", "'three'")
        if f.name == "kenney.ts":
            pieces = {
                "/assets/pieces/" + p.name: data(p)
                for p in (root / "assets/pieces").glob("*.glb")
            }
            text = (
                text[: text.index("const PIECE_URLS")]
                + "const PIECE_URLS="
                + js(pieces)
                + "\n"
                + text[text.index("const urlFor") :]
            )
        if f.name == "cars.ts":
            text = (
                text[: text.index("const MODEL_URLS")]
                + """const MODEL_URLS={'/assets/car-kit/race.glb':async()=>"""
                + js(data("assets/car-kit/race.glb"))
                + """}
const COLORMAP_URL="""
                + js(data("assets/car-kit/Textures/colormap.png", "image/png"))
                + "\n"
                + text[text.index("export const carKitLoader") :]
            )
            text = text.replace("import.meta.env.VITE_CAR", '"race"')
        if f.name == "asphalt.ts":
            text = "export const ASPHALT_LANE='lane',ASPHALT_MASK='asphalt';export function applyAsphalt(){}"
        f.write_text(text)
    tracks = {
        n: json.loads((root / "assets/track" / (n + ".json")).read_text())
        for n in ["crossover", "showcase"]
    }
    (tmp / "main.ts").write_text(
        "const tracks=" + js(tracks) + ";\n" + (web / "scene.ts").read_text()
    )
    subprocess.run(
        [
            "esbuild",
            "main.ts",
            "--bundle",
            "--minify",
            "--target=es2022",
            "--format=iife",
            "--outfile=" + str(out),
        ],
        check=True,
        cwd=tmp,
    )
    licenses = [
        root / "LICENSE",
        root / "assets/LICENSE",
        Path(os.environ["NODE_PATH"]) / "three/LICENSE",
    ]
    with out.open("a") as f:
        for p in licenses:
            f.write("\n/*! " + p.read_text().replace("*/", "* /") + " */\n")
