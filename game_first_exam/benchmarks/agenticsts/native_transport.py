"""Fixed native-game Unix transport, mounted into the trusted sidecar only.

No arbitrary destination, model calls, game rules, or agent-facing endpoints.
"""
import argparse
import os
from pathlib import Path
import select
import socket
import socketserver
import stat
import sys

class Transport(socketserver.BaseRequestHandler):
    def handle(self):
        try:
            if self.server.host_role:
                target = socket.create_connection(('127.0.0.1', 8128), timeout=10)
            else:
                target = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                target.settimeout(10)
                target.connect(self.server.native_socket)
            with target:
                self.request.settimeout(30)
                target.settimeout(30)
                peers = (self.request, target)
                while True:
                    ready, _, _ = select.select(peers, (), (), 120)
                    if not ready: return
                    for source in ready:
                        data = source.recv(65536)
                        if not data: return
                        (target if source is self.request else self.request).sendall(data)
        except (OSError, TimeoutError):
            # A failed native connection remains a visible HTTP failure; never retry an action.
            return

class UnixServer(socketserver.ThreadingUnixStreamServer):
    daemon_threads = True
class LocalServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sidecar', action='store_true')
    parser.add_argument('--socket', default='/run/native-sts2/native.sock')
    args = parser.parse_args()
    if args.sidecar:
        server = LocalServer(('127.0.0.1', 8128), Transport)
        server.host_role, server.native_socket = False, args.socket
        if os.fork() == 0:
            server.serve_forever()
        server.server_close()
        os.execv(sys.executable, [sys.executable, '/srv/server.py'])
    else:
        path = Path(args.socket)
        path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        path.parent.chmod(0o700)
        if path.exists():
            info = path.lstat()
            if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid():
                raise RuntimeError('refusing to replace a non-owned native socket')
            path.unlink()
        with UnixServer(str(path), Transport) as server:
            server.host_role = True
            path.chmod(0o600)
            server.serve_forever()

if __name__ == '__main__':
    main()
