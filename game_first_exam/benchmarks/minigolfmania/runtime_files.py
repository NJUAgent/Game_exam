"""Install a pinned headless Mini Golf Mania engine, with no npm install scripts."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import time
from urllib.request import urlopen

REV = "02221db622d6f42e701a6bb710fd28d76e5bef07"
GAME = f"https://raw.githubusercontent.com/LCmaster/minigolf/{REV}/"
REGISTRY = "https://registry.npmjs.org/"
SOURCES = "ae3b9bd5989d3701fbbe3e99dc41668075c2ef528da00dbd51c38d2507c60cc5"
BUILD = "847846016a3aae70ac215a924e68c389ee9bd06b6b9bacbceed4ad5582d1ac1e"
ARCHIVES = {
    "three/-/three-0.155.0.tgz":
        "2ac85fd1488c8d1e450138fe830badd5b90d1411577fa637e8bf7b8ad1f649ae",
    "@dimforge/rapier3d-compat/-/rapier3d-compat-0.11.2.tgz":
        "eec83cb0a0e5fd1e321b8ffab5c6e8dc03ed6d186f5ef06a602c3dadca5a5b3d",
    "simplex-noise/-/simplex-noise-4.0.3.tgz":
        "51beccf6bcbd9ed4a895af10a99e2806f996fc7f6766daaf61c261776c7bdc62",
    "typescript/-/typescript-5.9.3.tgz":
        "10e108c9cf7d5f2879053dff18515fb405abf2ccef63eaaf017d9c571687a1d3",
}
LIBS = {
    "three": ("build/three.module.js", "examples/jsm/loaders/GLTFLoader.js",
              "examples/jsm/utils/BufferGeometryUtils.js"),
    "@dimforge/rapier3d-compat": ("rapier.cjs.js",),
    "simplex-noise": ("dist/esm/package.json", "dist/esm/simplex-noise.js"),
}
MODULES = """
courses/carnivalParkCourse courses/carnivalShowcaseHoles engine/GameEngine
engine/audio/AudioManager engine/audio/SoundBank engine/audio/SynthEffects
engine/course/BoosterVisuals engine/course/CourseFraming engine/course/CourseManager
engine/course/GoalCupManager engine/course/GoalCupVisuals engine/course/PropInstanceManager
engine/course/SocketSolver engine/course/TileBooster engine/course/TilePhysics
engine/course/TilePlacement engine/course/TileSocketGraph engine/course/TileSwapPlanner
engine/course/TileWindmill engine/course/WindmillVisuals engine/kitbash/AssetLoader
engine/kitbash/StylizedMaterials engine/physics/PhysicsWorld engine/physics/SeamWelder
engine/player/AimArrowMesh engine/player/BallController engine/player/BallWindTrail
engine/player/SlingshotInput engine/player/TouchGestureHelper engine/scene/CameraController
engine/scene/ParkBackdrop engine/scene/RenderPipeline engine/scene/ViewportFov
engine/spline/KitVocabulary engine/spline/PolylineMath engine/spline/SplineTrackSync
""".split()
PIECES = """
tee_box_6x6 straight_6m green_cup_standard_6x6
carnival_bridge_pond_6x12 carnival_green_cup_6x6 carnival_ramp_down_15deg_6x6
carnival_ramp_up_15deg_6x6 carnival_split_lane_6x12 carnival_straight_6m carnival_tee_6x6
carnival_tunnel_6x6 carnival_turn_30deg_rounded carnival_turn_45deg_rounded
carnival_turn_60deg_rounded carnival_turn_90deg_rounded carnival_windmill_6x12
prop_bigtop_gate_6m prop_boulder_faceted prop_bumper_peg_blue prop_bumper_peg_red
prop_bumper_peg_yellow prop_bumper_star_pink prop_carnival_arch_6m prop_carnival_booster_pad
prop_carnival_hoop_6m prop_carnival_tent_pavilion prop_carnival_wedge_bumper prop_grass_tuft
prop_lantern_bunting prop_rock_arch_cluster_med prop_rock_spire_large prop_rock_twin_crag_large
prop_toadstool_pair prop_tree_puffy prop_wildflower_patch terrain_hill_knoll_6x6
terrain_pond_patch_6x6 terrain_waterfall_lagoon_12x12
""".split()
FILES = (["LICENSE", "static/models/kit/manifest.json"]
         + [f"src/lib/{m}.ts" for m in MODULES]
         + [f"static/models/kit/{p}.glb" for p in PIECES])

# Use Node's explicit file extensions for relative ES module imports.
COMPILE = r"""
const fs = require("node:fs");
const ts = require(process.argv[1]);
for (const name of process.argv.slice(2)) {
    const file = "src/lib/" + name;
    const js = ts.transpileModule(fs.readFileSync(file + ".ts", "utf8"), {
        compilerOptions: {target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.ES2022}
    }).outputText;
    fs.writeFileSync(file + ".mjs", js.replace(/from "([.][./a-zA-Z]+)"/g, 'from "$1.mjs"'));
}
"""


def download(url):
    for attempt in range(5):
        try:
            with urlopen(url, timeout=90) as response:
                return response.read(12_000_000)
        except OSError:
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


def store(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def digest(root):
    h = sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        h.update(path.relative_to(root).as_posix().encode() + b"\x00")
        h.update(sha256(path.read_bytes()).digest())
    return h.hexdigest()


def install(root):
    if root.exists() and any(root.iterdir()):
        raise ValueError("Use an empty install directory")

    def fetch_game(name):
        store(root / name, download(GAME + name))

    with tempfile.TemporaryDirectory() as work, ThreadPoolExecutor(max_workers=8) as pool:
        compiler = Path(work) / "typescript.js"
        archives = {name: pool.submit(download, REGISTRY + name) for name in ARCHIVES}
        list(pool.map(fetch_game, FILES))
        if digest(root) != SOURCES:
            raise ValueError("Mini Golf Mania source or course checksum mismatch")
        for name, request in archives.items():
            data = request.result()
            if sha256(data).hexdigest() != ARCHIVES[name]:
                raise ValueError(f"Archive checksum mismatch for {name}")
            package = name.split("/-/")[0]
            with tarfile.open(fileobj=BytesIO(data), mode="r:gz") as archive:
                if package == "typescript":
                    store(compiler, archive.extractfile("package/lib/typescript.js").read())
                    continue
                for path in ("package.json", "LICENSE", *LIBS[package]):
                    store(root / "node_modules" / package / path,
                          archive.extractfile("package/" + path).read())
        subprocess.run(["node", "-e", COMPILE, compiler, *MODULES], cwd=root, check=True)


def validate(root):
    if digest(root) != BUILD:
        raise ValueError("Unexpected Mini Golf Mania build. Reinstall in an empty directory.")


if __name__ == "__main__":
    output = Path(sys.argv[1])
    install(output)
    validate(output)
