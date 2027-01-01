"""Use the same Unity process until game over."""
import uuid
import server
from instance_schema import WAIT


class SettlingGame(server.Game):
    handoff = None

    def check_time(self):
        if self.handoff is None:
            super().check_time()

    def finalize(self, reason):
        if self.final is None and reason in ("time_limit", "agent_finished"):
            health = self.adapter.metrics()["base_health"]
            self.handoff = (self.steps, reason, health)
            self.recorder.event({"event": "settlement", "step": self.steps, "reason": reason,
                                 "base_health": health})
            while self.final is None:
                rid = uuid.uuid4().hex
                try:
                    self.submit({"request_id": rid, "expected_step": self.steps, "action": WAIT})
                except server.EnvironmentFault:
                    # The failed Unity transition was sealed as an invalid attempt.
                    return
                finally:
                    self.requests.pop(rid, None)
            return
        super().finalize(reason)

    def _seal(self, reason, success, metrics, error=None):
        if metrics is not None:
            steps, trigger, health = self.handoff or (self.steps, reason, metrics["base_health"])
            metrics.update(agent_steps=steps, settlement_steps=self.steps - steps,
                           control_end=trigger, health_at_handoff=health)
        super()._seal(reason, success, metrics, error)


if __name__ == "__main__":
    server.Game = SettlingGame
    server.main()
