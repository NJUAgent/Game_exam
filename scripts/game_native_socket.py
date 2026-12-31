"""Allow the simulator to reach one trusted native host socket."""
import os
from pathlib import Path
import stat

BRIDGES = {
    "agenticsts": ("RCB_STS2_SOCKET", "native.sock", "/run/native-sts2/native.sock"),
    "lolplay": ("RCB_GAME_SOCKET", "game.sock", "/run/game/game.sock"),
}


def declared(benchmark):
    entry = BRIDGES.get(benchmark)
    if not entry:
        return None
    key, filename, target = entry
    return f"${{{key}:?provide a private socket}}:{target}:ro"


def resolved_mount(benchmark):
    entry = BRIDGES.get(benchmark)
    if not entry:
        return None
    key, filename, target = entry
    source = Path(os.environ.get(key, ""))
    directory = source.parent
    if (not source.is_absolute() or source.name != filename or ":" in str(source)
            or directory != directory.resolve()):
        raise ValueError(f"{key} requires a canonical absolute Docker-host path")
    try:
        parent = directory.stat()
        endpoint = source.lstat()
    except OSError as exc:
        raise ValueError(f"Set {key} to a private directory with a running {filename} listener") from exc
    if (not stat.S_ISDIR(parent.st_mode) or parent.st_uid != os.getuid() or parent.st_mode & 0o077
            or not stat.S_ISSOCK(endpoint.st_mode) or endpoint.st_uid != os.getuid() or endpoint.st_mode & 0o077):
        raise ValueError(f"{key} must contain a private socket owned by the invoking user")
    return str(source), target


def validate_rendered(compose, expected, harbor_mounts=()):
    auto = {(mount["source"], mount["target"], bool(mount.get("read_only")))
            for mount in harbor_mounts if mount["type"] == "bind"}
    actual = []
    for name, service in compose["services"].items():
        for mount in service.get("volumes", []):
            if mount.get("type") != "bind":
                continue
            if name == "main" and (mount.get("source"), mount.get("target"),
                                   bool(mount.get("read_only"))) in auto:
                continue
            if name == "rcb_monitor" and mount["target"] == "/opt/rcb_monitor/limits.json":
                continue
            label = (name, mount.get("source"), mount.get("target"), mount.get("read_only"))
            actual.append(label)
    want = [] if expected is None else [("sim", *expected, True)]
    if actual != want:
        raise ValueError("unexpected native socket mount after Compose merge")
