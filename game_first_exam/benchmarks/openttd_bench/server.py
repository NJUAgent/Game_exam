"""Start the native control plane and collect the final accounting snapshot."""
import json
import hashlib
import os
from pathlib import Path
import secrets
import lzma
import subprocess
import sys
import time
from statistics import median

ROOT = Path("/opt/openttd")
READY = Path("/run/openttd/boot-complete")
# Measured from the pinned two_towns_rail scenario, seed 101. O1 has no survey slot.
TWO_TOWNS_SHA256 = "2640370559aa5b6dd036f981024de94d3e153f54707f27dcf4908cfef8dd3e1a"


def publish_terminal_save(source, target, timeout=15):
    """Wait for the pinned server's asynchronous OTTX/XZ writer to finish."""
    deadline = time.monotonic() + timeout
    while True:
        try:
            raw = source.read_bytes()
            if len(raw) >= 8:
                if raw[:4] != b"OTTX":
                    raise ValueError("unexpected OpenTTD save format")
                # An existing non-empty save may contain only whole output
                # blocks. Require the XZ footer and integrity check as well.
                reader = lzma.LZMADecompressor(format=lzma.FORMAT_XZ)
                if reader.decompress(raw[8:]) and reader.eof and not reader.unused_data:
                    pending = target.with_suffix(".partial")
                    pending.write_bytes(raw)
                    pending.replace(target)
                    return
        except FileNotFoundError:
            pass  # The admin acknowledgement can precede file creation.
        if time.monotonic() >= deadline:
            raise TimeoutError("OpenTTD terminal save was not complete")
        time.sleep(0.1)


def check_layout(cfg, signature):
    expected = cfg["town_sha256"]
    if cfg["family"] == "O1":
        if cfg["seed"] != 101 or expected is not None:
            raise ValueError("Expected the fixed O1 map")
        expected = TWO_TOWNS_SHA256
    if not expected or expected != signature["sha256"]:
        raise ValueError("Map differs from the expected town layout")


def start(spec):
    (ROOT / "world.json").write_text(json.dumps(spec.world()))
    seats = {"tokens": {"company-zero": 0}, "admin": secrets.token_hex(32)}
    (ROOT / "seats.json").write_text(json.dumps(seats))
    return [sys.executable, str(ROOT / "init_game.py"), "--root", str(ROOT),
            "--world", str(ROOT / "world.json"), "--seats", str(ROOT / "seats.json")]


def map_distance():
    from openttd_client import Game
    game = Game(token="company-zero")
    towns = []
    while True:
        result = game.inspect.towns(offset=len(towns), limit=50)
        towns.extend(result["towns"])
        if len(towns) == result["total"]:
            break
        if not result["towns"]:
            raise ValueError("Missing towns")
    distance = median(min(abs(a["x"]-b["x"]) + abs(a["y"]-b["y"]) for b in towns if b["id"] != a["id"])
                  for a in towns)
    coordinates = sorted((t["id"], t["x"], t["y"]) for t in towns)
    return dict(distance=distance, sha256=hashlib.sha256(json.dumps(coordinates).encode()).hexdigest())


def main(op):
    from openttd_bench.schema import schema_json
    from openttd_bench.tasks import two_towns_rail, versus_ai_rail

    if op == "client":
        for folder in (ROOT, ROOT / "client/openttd_client"):
            (folder / "schema.json").write_text(schema_json())
        (folder / "cargo_table.json").write_text(json.dumps(two_towns_rail.spec(101).cargo_table()))
        return
    if op == "survey":
        with subprocess.Popen(start(versus_ai_rail.spec(int(sys.argv[2])))) as proc:
            try:
                for _ in range(300):
                    if proc.poll() is not None:
                        raise RuntimeError("OpenTTD boot failed")
                    if READY.exists():
                        print("TOWNS", json.dumps(map_distance()), flush=True)
                        return
                    time.sleep(1)
                raise TimeoutError("Map did not boot")
            finally:
                if proc.poll() is None:
                    proc.terminate()
    cfg = json.loads(Path("/instance.json").read_text())
    spec = (two_towns_rail if cfg["family"] == "O1" else versus_ai_rail).spec(cfg["seed"])
    if op == "ready":
        if not READY.exists():
            raise SystemExit(1)
        checked = Path("/run/openttd/checked")
        if not checked.exists():
            signature = map_distance()
            check_layout(cfg, signature)
            Path("/evidence/towns.json").write_text(json.dumps(signature))
            checked.touch()
        return
    if op == "boot":
        args = start(spec)
        os.execv(args[0], args)
    if op == "collect":
        from init_game import Admin
        token = json.loads((ROOT / "seats.json").read_text())["admin"]
        admin = Admin("http://127.0.0.1:8000", token)
        # Ten simulated years can take more than half an hour if the player
        # never advanced the clock. The company seat has already been stopped.
        run_out = 1800 if cfg["family"] == "O1" else 2400
        receipt = admin.call("POST", "/api/admin/run_out", {"timeout_seconds": run_out}, timeout=run_out + 120)
        snapshot = admin.call("GET", "/api/admin/snapshot", timeout=120)
        Path("/evidence/final.json").write_text(json.dumps([cfg, receipt, snapshot]))
        # The dedicated server has no screen. Preserve the native final world
        # only after the grading snapshot, without polling or pausing live play.
        try:
            save = admin.call("POST", "/api/admin/save", {"name": "terminal"}, timeout=15)
            publish_terminal_save(Path(save["path"]), Path("/evidence/terminal.sav"))
        except Exception as exc:
            print(f"Optional OpenTTD save unavailable: {exc}", file=sys.stderr)
    else:
        raise ValueError(op)


if __name__ == "__main__":
    main(sys.argv[1])
