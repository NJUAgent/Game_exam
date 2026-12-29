"""Commands available inside a FightingICE Arena training task."""
import argparse
from base64 import b64encode
import json
from pathlib import Path
from http.client import HTTPConnection
import stat
import time


LIMIT = 64 * 1024 * 1024
REQUEST_LIMIT = LIMIT * 4 // 3 + 1024 * 1024


def bundle(root):
    if root.is_symlink() or not root.is_dir() or not (root / "controller.py").is_file():
        raise ValueError("supply a controller directory containing controller.py")
    files, total = {}, 0
    for directory, dirs, names in root.walk():
        if any((directory / name).is_symlink() for name in dirs):
            raise ValueError("controller directories may contain only regular files")
        dirs[:] = [name for name in dirs if name != "__pycache__"]
        for name in sorted(names):
            path = directory / name
            if not stat.S_ISREG(path.lstat().st_mode):
                raise ValueError("controller directories may contain only regular files")
            with path.open("rb") as stream:
                content = stream.read(LIMIT - total + 1)
            total += len(content)
            if total > LIMIT or len(files) >= 1024:
                raise ValueError("controller bundle exceeds 64 MiB or 1,024 files")
            files[path.relative_to(root).as_posix()] = b64encode(content).decode("ascii")
    return files


def request(data):
    peer = HTTPConnection("sim", 8000, timeout=15)
    try:
        peer.request("POST", "/coach", json.dumps(data), {"Content-Type": "application/json"})
        response = peer.getresponse()
        if response.status != 202:
            raise RuntimeError(f"coach returned HTTP {response.status}")
        ticket = json.loads(response.read(65536))["ticket"]
        until = time.monotonic() + 150
        while time.monotonic() < until:
            peer.request("GET", ticket)
            response = peer.getresponse()
            body = response.read(65536)
            if response.status == 200:
                return json.loads(body)
            if response.status != 202:
                raise RuntimeError(f"coach returned HTTP {response.status}")
            time.sleep(.5)
        raise TimeoutError("practice timed out")
    finally:
        peer.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("time")
    spar = sub.add_parser("spar")
    spar.add_argument("level", type=int, choices=(1, 2, 3))
    spar.add_argument("--controller", type=Path, default=Path("/app/output"))
    spar.add_argument("--side", choices=("p1", "p2"), default="p1")
    submit = sub.add_parser("submit")
    submit.add_argument("practice_id", type=int)
    args = parser.parse_args()
    data = {"command": args.command}
    if args.command == "spar":
        data.update(level=args.level, side=args.side, files=bundle(args.controller))
    elif args.command == "submit":
        data["practice_id"] = args.practice_id
    result = request(data)
    print(json.dumps(result, indent=2))
    return int("error" in result)


if __name__ == "__main__":
    raise SystemExit(main())
