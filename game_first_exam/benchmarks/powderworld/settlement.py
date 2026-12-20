"""Complete the Powderworld scoring window without granting extra control time."""
import uuid

import server
from instance_schema import HORIZON


class SettlingGame(server.Game):
    handoff = None

    def check_time(self):
        # submit() and its response both check the clock.
        if self.handoff is None:
            super().check_time()

    def finalize(self, reason):
        if self.final is not None or reason not in ("time_limit", "agent_finished"):
            return super().finalize(reason)

        self.handoff = (self.steps, reason)
        self.recorder.event({"event": "settlement", "step": self.steps, "reason": reason})
        while self.final is None and self.steps < HORIZON:
            rid = uuid.uuid4().hex
            try:
                self.submit({"request_id": rid, "expected_step": self.steps, "action": "0 0 0 0 0"})
            except server.EnvironmentFault:
                # The service already sealed an invalid attempt. Allow evidence collection.
                return
            finally:
                self.requests.pop(rid, None)

    def _seal(self, reason, success, metrics, error=None):
        if metrics is not None:
            steps, trigger = self.handoff or (self.steps, reason)
            metrics.update(agent_steps=steps, settlement_steps=self.steps - steps, control_end=trigger)
        super()._seal(reason, success, metrics, error)
