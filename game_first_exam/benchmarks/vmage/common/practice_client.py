"""Public client for isolated V-MAGE practice episodes."""
import uuid

from game_client import GameClient


class PracticeClient(GameClient):
    def start(self, level):
        return self.request("/start", {"level": level})

    def observe(self, episode):
        return self.request(f"/episodes/{episode}/observe")

    def status(self, episode):
        return self.request(f"/episodes/{episode}/status")

    def step(self, episode, action, expected_step, request_id=None):
        return self.request(f"/episodes/{episode}/submit", {
            "action": action, "expected_step": expected_step,
            "request_id": request_id or str(uuid.uuid4()),
        })

    act = step
