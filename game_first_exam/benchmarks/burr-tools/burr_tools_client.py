"""Public client for the Turning Disassembly path-check endpoint."""
from uuid import uuid4

from game_client import GameClient as StandardClient


class GameClient(StandardClient):
    def check(self, action, *, expected_step, request_id=None):
        return self.request("/check", {"action": action, "expected_step": expected_step,
                                       "request_id": request_id or str(uuid4())})
