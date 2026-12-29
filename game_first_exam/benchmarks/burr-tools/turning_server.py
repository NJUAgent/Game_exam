"""Turn previews for BurrTools; the shared game server still owns live actions."""
import json
import re

import server


class TurningGame(server.Game):
    def _setup(self, *args):
        super()._setup(*args)
        self.check_requests = {}

    def check_turn(self, body):
        self.check_time()
        if not isinstance(body, dict) or set(body) != {"action", "expected_step", "request_id"}:
            raise ValueError("require action, expected_step, request_id only")
        action, step, rid = body["action"], body["expected_step"], body["request_id"]
        if type(step) is not int or not isinstance(rid, str) or not 1 <= len(rid) <= 80:
            raise ValueError("invalid step or request_id")
        if rid in self.check_requests:
            old_body, reply = self.check_requests[rid]
            if body != old_body:
                raise ValueError("request_id reused with different payload")
            return reply
        if self.final is not None:
            raise ValueError("episode closed")
        if step != self.steps:
            raise ValueError("stale expected_step; observe before checking")
        spec = self._spec["path_check"]
        remaining = spec["max_checks"] - len(self.check_requests)
        if remaining <= 0:
            raise ValueError("path check budget exhausted")
        schema = spec["action_schema"]
        if not isinstance(action, str) or len(action) > schema["max_length"] or not re.fullmatch(schema["pattern"], action):
            raise ValueError("path checks only accept turn and counterturn commands")
        self.start()
        try:
            result = self.adapter.check_turn(action)
            reply = {"step": self.steps, "checks_remaining": remaining - 1, **result}
            self.recorder.event({"event": "path_check", "request_id": rid, "action": action, **reply})
        except Exception as exc:
            self.fault(exc, "path_check")
            raise server.EnvironmentFault("path check failed; attempt is invalid") from exc
        self.check_requests[rid] = (body, reply)
        self.check_time()
        return reply


class TurningHandler(server.Handler):
    def do_POST(self):
        if self.path != "/check":
            return super().do_POST()
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096:
                raise ValueError("body must be 1..4096 bytes")
            body = json.loads(self.rfile.read(length))
            self.reply(200, self.server.game.check_turn(body))
        except (ValueError, TypeError) as exc:
            self.reply(400, {"error_category": "invalid_request", "error": str(exc)})
        except server.EnvironmentFault:
            self.reply(500, {"error_category": "environment", "error": "environment unavailable"})


if __name__ == "__main__":
    # Entry-point wiring is local to this simulator process.
    server.Game, server.Handler = TurningGame, TurningHandler
    server.main()
