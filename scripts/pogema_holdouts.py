"""Restore or check the frozen POGEMA manifests on a trusted Docker host."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

import task_conventions as tc


BUNDLE = tc.REPO_ROOT / "configs/pogema/holdouts"
ROLES = (16, 32)


def verify(n, raw):
    task = tc.task_dir(f"pogema-practice{n}-i01-standard")
    rows = json.loads(raw.decode("utf-8"))
    if not isinstance(rows, list) or len(rows) != 10:
        raise ValueError(f"{n}.json must contain ten ordered records")
    # Same canonical encoding as runtime/server.py. Never log private records.
    encoded = json.dumps(rows, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    digest = hashlib.sha256(encoded).hexdigest()
    for name in ("environment/sim/instance.json", "tests/instance.json"):
        instance = json.loads((task / name).read_text())
        if instance["num_agents"] != n or instance["initial_state_sha256"] != digest:
            raise ValueError(f"{n}.json does not match {task.name}/{name}. Obtain the original release.")
    return digest


def restore(directory, key):
    if directory.exists():
        raise ValueError("restore requires a new directory; omit --restore to check an existing one")
    with tempfile.TemporaryDirectory() as home:
        files = {}
        for n in ROLES:
            result = subprocess.run(
                ["gpg", "--no-options", "--homedir", home, "--batch", "--no-symkey-cache",
                 "--pinentry-mode", "loopback", "--passphrase-file", str(key),
                 "--decrypt", str(BUNDLE / f"{n}.json.asc")],
                stdout=subprocess.PIPE, check=True,
            )
            verify(n, result.stdout)
            files[n] = result.stdout
    # Verify both before creating the directory. Keep the key outside this directory.
    directory.mkdir(mode=0o700)
    for n, data in files.items():
        with (directory / f"{n}.json").open("xb") as stream:
            os.fchmod(stream.fileno(), 0o600)
            stream.write(data)


def check(directory):
    if not directory.is_absolute() or directory.is_relative_to(tc.REPO_ROOT):
        raise ValueError("use an absolute directory outside the checkout")
    if {p.name for p in directory.iterdir()} != {f"{n}.json" for n in ROLES}:
        raise ValueError("the private directory must contain only 16.json and 32.json")
    verified = {}
    for n in ROLES:
        path = directory / f"{n}.json"
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"{path.name} must be a regular file")
        raw = path.read_bytes()
        print(f"{path.name}  {verify(n, raw)}", flush=True)
        verified[f"RCB_POGEMA_{n}"] = json.dumps(json.loads(raw), separators=(",", ":"))
    return verified


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--restore", type=Path, metavar="KEY_FILE",
                        help="decrypt both release files into a new RCB_POGEMA_HOLDOUTS directory")
    parser.add_argument("--harbor", nargs=argparse.REMAINDER, metavar="ARG",
                        help="launch native Harbor with verified simulator inputs (put this option last)")
    args = parser.parse_args()
    path = Path(os.environ.get("RCB_POGEMA_HOLDOUTS", ""))
    if not path.is_absolute() or path.resolve().is_relative_to(tc.REPO_ROOT):
        parser.error("set RCB_POGEMA_HOLDOUTS to an absolute private directory outside the checkout")
    try:
        if args.restore:
            restore(path.resolve(), args.restore)
        verified = check(path.resolve())
        if args.harbor is not None:
            if not args.harbor or args.harbor[0] != "run":
                parser.error("--harbor expects run followed by Harbor arguments")
            os.execvpe("harbor", ["harbor", *args.harbor], {**os.environ, **verified})
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
