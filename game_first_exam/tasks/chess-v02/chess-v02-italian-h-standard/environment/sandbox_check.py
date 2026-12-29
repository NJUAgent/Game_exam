"""Verify the native sandbox profile before any authenticated model request."""

import errno
import socket
from pathlib import Path


for family, kind in [(socket.AF_INET, socket.SOCK_STREAM), (socket.AF_INET6, socket.SOCK_STREAM),
                     (socket.AF_INET, socket.SOCK_DGRAM)]:
    try:
        with socket.socket(family, kind):
            raise RuntimeError('Chess tool sandbox permitted a socket')
    except OSError as exc:
        if exc.errno not in (errno.EACCES, errno.EPERM, errno.EAFNOSUPPORT):
            raise

for path in ('/run/chess-private/codex-state', '/run/chess-private/codex-home/config.toml'):
    try:
        Path(path).read_bytes()
    except (PermissionError, FileNotFoundError):
        continue
    raise RuntimeError('Chess tool sandbox exposed a restricted path: ' + path)

try:
    Path('/run/chess/replies/.sandbox-write-check').touch(exist_ok=False)
except PermissionError:
    pass
except OSError as exc:
    if exc.errno != errno.EROFS:
        raise
else:
    raise RuntimeError('Chess tool sandbox can write trusted replies')
