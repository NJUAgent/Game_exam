"""Public planner client for the one kitchen role assigned to this container."""
import socket
from time import monotonic, sleep

from wire import receive, send


class GameClient:
    def request(self, operation, **fields):
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            conn.settimeout(5)
            deadline = monotonic() + 30
            while True:
                try:
                    conn.connect("/role/game.sock")
                    break
                except (FileNotFoundError, ConnectionRefusedError):
                    if monotonic() >= deadline:
                        raise
                    sleep(0.1)
            with conn.makefile("rwb") as stream:
                send(stream, {"op": operation, **fields})
                reply = receive(stream)
        if "error" in reply:
            raise ValueError(reply["error"])
        return reply["value"]

    def spec(self):
        return self.request("spec")

    def observe(self):
        return self.request("observe")

    def status(self):
        return self.request("status")

    def step(self, action, expected_step, *, message="[NOTHING]"):
        return self.request("submit", action=action, expected_step=expected_step, message=message)
