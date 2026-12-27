"""Seal the regular file from the private staging directory after main has stopped."""
import hashlib
import os
from pathlib import Path
import stat


def freeze(source=Path("/incoming/solution.py"), target=Path("/submission/solution.py")):
    try:
        info = source.lstat()
    except FileNotFoundError:
        info = None
    if info is None or not stat.S_ISREG(info.st_mode):
        target.unlink(missing_ok=True)
        return "missing"
    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    pending = target.with_suffix(".part")
    digest = hashlib.sha256()
    try:
        with os.fdopen(fd, "rb") as stream:
            snapshot = os.fstat(stream.fileno())
            if not os.path.samestat(info, snapshot) or not stat.S_ISREG(snapshot.st_mode):
                raise ValueError("Submission changed at cutoff")
            with pending.open("xb") as output:
                while block := stream.read(65536):
                    digest.update(block)
                    output.write(block)
                if output.tell() != snapshot.st_size or os.fstat(stream.fileno()).st_mtime_ns != snapshot.st_mtime_ns:
                    raise ValueError("Submission changed during collection")
        pending.chmod(0o444)
        pending.replace(target)
        return digest.hexdigest()
    finally:
        pending.unlink(missing_ok=True)
