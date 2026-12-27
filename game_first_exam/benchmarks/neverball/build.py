"""Build the native headless driver and compile the shipped Neverball maps."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent


def build(output):
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp)
        with tarfile.open(HERE / "source.tar.gz") as archive:
            archive.extractall(src, filter="data")

        # No SDL symbols are needed by the server. Use native geometry constants
        # without also pulling in the OpenGL renderer's declarations.
        (src / "SDL.h").touch()
        header = (src / "share/geom.h").read_text()
        (src / "share/geom.h").write_text(header[header.index("#define IMG_SHAD"):header.index("void geom_init")])
        config = (src / "share/config.c").read_text()
        keys = re.findall(r'&CONFIG_((?:CAMERA_[123]_|VIEW_|MOUSE_|JOYSTICK_)\w+),\s*"\w+",\s*(-?\d+)', config)
        (src / "config.h").write_text("".join(f"#define CONFIG_{k} ({v})\n" for k, v in keys)
                                      + "#define config_get_d(key) (key)\n#define config_set_d(key, val) ((void)0)\n")
        # mapclib reads texture dimensions to build UVs. No texture pixels are used.
        sizes = json.loads((HERE / "dimensions.json").read_text())
        (src / "sizes.h").write_text("".join(f'{{"{p}", {w}, {h}}},\n' for p, (w, h) in sizes.items()))
        modules = ["mapclib", "array", "vec3", "solid_base", "solid_vary", "solid_all",
                   "solid_sim_sol", "binary", "common", "ease"]
        exe = output / "neverball"
        subprocess.run(["cc", "-std=gnu11", "-O2", "-ffp-contract=off", "-fwrapv",
                        "-I.", "-Ishare", "-Iball", "-o", exe, HERE / "driver.c", "ball/game_common.c",
                        *(f"share/{f}.c" for f in modules), "-lm"], cwd=src, check=True)
        for level in sorted((src / "data").glob("map-*/*.map")):
            subprocess.run([exe, level.relative_to(src / "data"), output / level.with_suffix(".sol").name],
                           cwd=src / "data", check=True)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
