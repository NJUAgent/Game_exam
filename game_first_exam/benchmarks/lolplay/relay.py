"""One SSH stdio channel to a private, sim-only Unix socket."""
from pathlib import Path
import os
import socket
import sys


def transfer(reader, writer, limit):
    line = reader.readline(limit + 1)
    if not line:
        return False
    if len(line) > limit or not line.endswith(b'\n'):
        raise ValueError('bad frame')
    writer.write(line)
    writer.flush()
    return True


def relay(path):
    os.umask(0o077)
    path.parent.mkdir(mode=0o700, exist_ok=True)
    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(str(path))
        try:
            listener.listen(1)
            listener.settimeout(1800)
            conn, _ = listener.accept()
            with conn, conn.makefile('rb') as requests, conn.makefile('wb') as replies:
                while transfer(requests, sys.stdout.buffer, 16384):
                    if not transfer(sys.stdin.buffer, replies, 32 << 20):
                        break
        finally:
            path.unlink(missing_ok=True)


if __name__ == '__main__':
    relay(Path(__file__).resolve().parents[1] / 'runtime' / 'bridge' / 'game.sock')
