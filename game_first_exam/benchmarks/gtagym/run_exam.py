"""Prepare one GTAVBench batch with a verified renderer, then delegate to Harbor."""
import argparse
from fnmatch import fnmatchcase
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from uuid import uuid4

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import efe
from game_selection import MODES, NATIVE_SOURCES
from game_preflight import validate_task
from prepare_games import load_suite, prepare, select_tasks
from rendering import DRIVER_CAPS, WSL_ENV, WSL_LIBS, gpu_copy


def probe(image):
    # Same native stage, CPU/memory limits and Chromium as the exam, no external network.
    docker = ["docker", "run", "--rm", "--init", "--network", "none", "--pull=never",
              "--cpus", "10", "--memory", "6g", "--pids-limit", "512", "--gpus", "1",
              "-e", "NVIDIA_DRIVER_CAPABILITIES=" + DRIVER_CAPS, "-w", "/opt/gtagym"]
    backend = "nvidia"
    if Path("/dev/dxg").exists() and Path("/usr/lib/wsl/lib").is_dir():
        # Select the active driver from NVIDIA Container Toolkit, not from old driver folders.
        driver = subprocess.check_output([*docker, image, "sh", "-c", "ls -d /usr/lib/wsl/drivers/nv*.inf_*"],
                                         text=True, stderr=subprocess.PIPE, timeout=30).strip()
        if not re.fullmatch(r"/usr/lib/wsl/drivers/nv[\w.-]+\.inf_[\w.-]+", driver):
            raise ValueError("could not identify a unique WSL NVIDIA driver")
        os.environ["GTAGYM_WSL_DRIVER"] = Path(driver).name
        for key, value in WSL_ENV.items():
            docker += ["-e", f"{key}={value}"]
        for path in WSL_LIBS:
            path = path.replace("${GTAGYM_WSL_DRIVER:?}", Path(driver).name)
            docker += ["--mount", f"type=bind,src={path},dst={path},readonly"]
        backend = "wsl"
    result = subprocess.run([*docker, "-i", image, "node", "--experimental-transform-types",
                             "--input-type=module", "-"], input=(HERE / "probe.mjs").read_text(),
                            text=True, capture_output=True, timeout=60, check=True)
    info = json.loads(result.stdout)
    if info.get("renderer") != "gpu" or not info.get("renderer_name"):
        raise ValueError("unexpected WebGL probe response")
    return backend, info["renderer_name"]


def select_renderer(request, sim):
    if request == "cpu":
        return "cpu", "forced"
    if (Path("/dev/dxg").exists() and Path("/usr/lib/wsl/lib").is_dir()
            and os.environ.get("GAME_NETWORK", "restricted") == "restricted"):
        if request == "gpu":
            raise SystemExit("Restricted WSL jobs cannot mount host GPU libraries. Use --renderer cpu.")
        return "cpu", "restricted WSL jobs cannot mount host GPU libraries"
    # An image build failure affects both modes and must not turn into a CPU result.
    image = subprocess.check_output(["docker", "build", "-q", "--target", "native", str(sim)],
                                    text=True, timeout=2400).strip()
    try:
        return probe(image)
    except (ValueError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        detail = getattr(error, "stderr", None) or str(error)
        reason = str(detail).strip()[-500:]
        if request == "gpu":
            raise SystemExit("GTAGym GPU preflight failed: " + reason) from error
        return "cpu", "GPU preflight failed: " + reason


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--renderer", choices=["auto", "cpu", "gpu"], default="auto")
    parser.add_argument("-i", "--include-task-name", action="append", default=[])
    parser.add_argument("--family", action="append", default=[])
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("harbor", nargs=argparse.REMAINDER, help="pass Harbor agent options after --")
    args = parser.parse_args()
    rest = args.harbor[1:] if args.harbor[:1] == ["--"] else args.harbor
    other_sources = (NATIVE_SOURCES - {"--config"}) | {
        "-t", "-d", "-p", "--path", "--game-suite", "--benchmark", "--all", "--core",
        "--family", "--list", *MODES}
    if any(arg.split("=", 1)[0] in other_sources for arg in rest):
        parser.error("select GTAVBench tasks before -- and pass only Harbor run options after it")
    if efe.engine_of(rest) != "docker":
        parser.error("the GTAVBench renderer launcher requires local Docker")
    suite, plans = load_suite(ROOT / "configs/game_suites/gtagym-exam.toml")
    rows = [r for r in select_tasks(suite, families=args.family)
            if not args.include_task_name or any(fnmatchcase(r["name"], p) for p in args.include_task_name)]
    if not rows:
        parser.error("no matching GTAVBench task")
    if args.list:
        print("\n".join(r["name"] for r in rows))
        return 0
    if not rest and not args.prepare_only:
        parser.error("provide Harbor options after -- or use --prepare-only")
    efe.load_env()
    first = plans[rows[0]["name"]][0]
    backend, detail = select_renderer(args.renderer, first / "environment/sim")
    renderer = "cpu" if backend == "cpu" else "gpu"
    record = dict(requested=args.renderer, renderer=renderer, backend=backend, detail=detail)
    print("GTAGym", json.dumps(record), file=sys.stderr, flush=True)
    output = ROOT / "jobs/prepared" / f"gtagym-{backend}-{uuid4().hex}.json"
    with tempfile.TemporaryDirectory() as tmp:
        for row in rows:
            name = row["name"]
            source, _, instance = plans[name]
            if instance["renderer"] != "cpu":
                raise ValueError("expected a canonical CPU source task")
            if renderer == "gpu":
                plans[name] = validate_task(row, gpu_copy(source, tmp, backend))
        from game_agent_config import validate_game_sources
        config = validate_game_sources(rest)
        who = efe._instruction_target(config, {}, [plans[r["name"]] for r in rows]) if config else None
        prepare(suite, plans, rows, output, instruction_target=who)
    output.with_suffix(".renderer.json").write_text(json.dumps(record, indent=2) + "\n")
    print(output, flush=True)
    if args.prepare_only:
        return 0
    return efe.run(["-c", str(output), *rest])


if __name__ == "__main__":
    sys.exit(main())
