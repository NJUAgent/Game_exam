"""Only the similarity sidecar receives the embedding credential."""
import os
from pathlib import Path
import socket
import time

from wire import receive, send


def configure(modules):
    # The paired Harbor agent writes stdin to this private FIFO once. No key in
    # Compose, job arguments, mounted files, the simulator or either role.
    pipe = Path("/dev/shm/embedding.pipe")
    os.mkfifo(pipe, mode=0o600)
    try:
        key = pipe.read_bytes().strip()
    finally:
        pipe.unlink(missing_ok=True)
    if not key:
        raise ValueError("Missing embedding credential")
    # The upstream helper reopens its configured path on each request.
    fd = os.memfd_create("embedding", flags=os.MFD_CLOEXEC)
    os.write(fd, key)
    os.lseek(fd, 0, os.SEEK_SET)
    modules.gpt4_key_file = f"/proc/self/fd/{fd}"
    modules.openai_key = key.decode()
    modules.openai.api_base = os.environ["OPENAI_BASE_URL"]


def main():
    from collab import modules
    configure(modules)
    while True:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            try:
                conn.connect("/role/planner.sock")
            except (FileNotFoundError, ConnectionRefusedError):
                time.sleep(0.1)
                continue
            with conn.makefile("rwb") as stream:
                try:
                    item = receive(stream)
                except (ConnectionResetError, ValueError):
                    continue
                if item["op"] != "similar" or len(item["lines"]) != 2:
                    raise ValueError("Expected one pair of sentences")
                try:
                    value = bool(modules.if_two_sentence_similar_meaning("", "", *item["lines"]))
                except Exception as exc:
                    send(stream, {"error": type(exc).__name__})
                    raise RuntimeError("Similarity service failed") from None
                send(stream, {"value": value})


if __name__ == "__main__":
    main()
