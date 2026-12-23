"""Make deterministic GPU task copies for Harbor and for independent lock verification."""
import json
from pathlib import Path
import shutil

import task_conventions as tc

DRIVER_CAPS = "graphics,compute,utility"
# WSL's CUDA passthrough alone cannot provide hardware WebGL. Only the private
# simulator may read the D3D12 bridge and the NVIDIA user-mode driver.
WSL_ENV = {"LD_LIBRARY_PATH": "/usr/lib/wsl/lib", "EGL_PLATFORM": "surfaceless",
           "GALLIUM_DRIVER": "d3d12", "MESA_D3D12_DEFAULT_ADAPTER_NAME": "NVIDIA"}
WSL_LIBS = ["/usr/lib/wsl/lib/" + name for name in
            ("libdxcore.so", "libd3d12.so", "libd3d12core.so", "libnvidia-gpucomp.so")]
WSL_LIBS.append("/usr/lib/wsl/drivers/${GTAGYM_WSL_DRIVER:?}/libnvwgf2umx.so")


def gpu_copy(source, parent, backend):
    """Only the renderer and simulator's resource declarations change."""
    if backend not in ("nvidia", "wsl"):
        raise ValueError("unknown GPU backend")
    task = shutil.copytree(source, Path(parent) / source.name)
    files = [task / "environment/sim/instance.json", task / "tests/instance.json"]
    instance = json.loads(files[0].read_bytes())
    if instance != json.loads(files[1].read_bytes()) or instance["renderer"] != "cpu":
        raise ValueError("expected matching canonical GTAVBench instances")
    instance["renderer"] = "gpu"
    for path in files:
        path.write_text(json.dumps(instance, indent=2) + "\n", encoding="utf-8", newline="\n")

    compose = task / "environment/docker-compose.yaml"
    text = compose.read_text()
    if text.count("\n  sim:\n") != 1 or text.count("    environment:\n      RCB_WALL_CLOCK_S:") != 1:
        raise ValueError("unexpected GTAGym simulator layout")
    reservation = """    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
"""
    env = {"NVIDIA_DRIVER_CAPABILITIES": DRIVER_CAPS}
    if backend == "wsl":
        env.update(WSL_ENV)
        reservation += "    volumes:\n" + "".join(f"      - {p}:{p}:ro\n" for p in WSL_LIBS)
    text = text.replace("\n  sim:\n", "\n  sim:\n" + reservation)
    inserts = "".join(f"      {key}: {value}\n" for key, value in env.items())
    compose.write_text(text.replace("      RCB_WALL_CLOCK_S:", inserts + "      RCB_WALL_CLOCK_S:"))
    # Preserve the standard main-only enforcement scope. The sim is observed.
    caps = tc.rule_caps(task)
    caps["sim"]["gpu_memory_gb"] = 8
    tc.rcb_monitor_inject.apply(task, caps)
    tc.write_if_changed(task / "README.md", tc.render_readme(task).replace("CPU rendering", "GPU rendering"))
    tc.write_if_changed(task / "DIGEST", tc.digest(task) + "\n")
    return task
