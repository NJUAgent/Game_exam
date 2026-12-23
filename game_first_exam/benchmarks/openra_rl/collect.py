"""Copy only the last regular file after Harbor ends the agent session."""
import hashlib
import http.client
import json
import os
import stat
from urllib.parse import urlsplit

from game_client import GameClient


def collect(path="/submission/solution.py"):
    client = GameClient(startup_timeout=10, request_timeout=15)
    client.wait_ready()
    url = urlsplit(client.url)
    conn = http.client.HTTPConnection(url.hostname, url.port, timeout=15)
    fd = None
    try:
        try:
            entry = os.lstat(path)
            if stat.S_ISREG(entry.st_mode):
                fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except FileNotFoundError:
            pass
        present = fd is not None
        size = 0
        if present:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or not os.path.samestat(entry, info):
                raise ValueError("Submission changed at the deadline")
            size = info.st_size
        conn.putrequest("PUT", "/submission" if present else "/missing")
        conn.putheader("Content-Length", str(size))
        conn.endheaders()
        digest = hashlib.sha256()
        if present:
            while block := os.read(fd, 65536):
                digest.update(block)
                conn.send(block)
        response = conn.getresponse()
        expected = digest.hexdigest() if present else "missing"
        if response.status != 200 or json.load(response) != {"sha256": expected}:
            raise RuntimeError("Failed to transfer the frozen submission")
    finally:
        if fd is not None:
            os.close(fd)
        conn.close()


if __name__ == "__main__":
    collect()
