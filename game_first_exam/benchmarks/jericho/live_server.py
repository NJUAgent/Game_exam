"""Add an atomic, read-only spectator snapshot to the standard Jericho service."""
import json
import logging
import re
import time
from base64 import b64encode
from difflib import SequenceMatcher

import server


MAP_GAMES = {"detective", "temple", "spiritwrak"}


class SpectatedGame(server.Game):
    _action = None
    _snapshot = None
    _room = None
    _sequence = 0

    def submit(self, body):
        self._action = body.get("action") if isinstance(body, dict) else None
        try:
            return super().submit(body)
        finally:
            self._action = None

    def capture_observation(self):
        super().capture_observation()
        reward = None if self.steps == 0 else self.reward - (self._snapshot or {}).get("return", 0)
        frame = self.output / "replay.last.png"
        png = None
        if not self.recorder.error:
            try:
                png = b64encode(frame.read_bytes()).decode("ascii")
            except OSError:
                pass  # Text and scoring remain available if rendering has no frame.
        self._snapshot = {
            "step": self.steps,
            "action": self._action,
            "reward": reward,
            "return": self.reward,
            "score": self.adapter.info["score"],
            "max_score": self.adapter.max_score,
            "feedback": self._observation["feedback"],
            "frame_png_base64": png,
        }
        event = {key: value for key, value in self._snapshot.items() if key != "frame_png_base64"}
        event["room"] = self._visible_room(event["feedback"])
        self._record_event("step", **event)
        if not self.terminated and not self.truncated:
            self._publish()

    def _seal(self, reason, success, metrics, error=None):
        super()._seal(reason, success, metrics, error)
        self._record_event("end", step=self.final["steps"], reason=reason, success=success)
        self._publish()

    def _visible_room(self, feedback):
        family = self.instance["family"]
        if family not in MAP_GAMES:
            return None
        lines = [line.strip() for line in feedback.splitlines() if line.strip()]
        if any(line.casefold() == "darkness" for line in lines) or "pitch black" in feedback.casefold():
            self._room = None
            return None
        try:
            location = self.adapter.env.get_player_location()
            if location is None or location.num <= 0:
                self._room = None
                return None
            if self._room and self._room["id"] == location.num:
                return self._room
            self._room = None
            name = location.name.strip().casefold()
            if not name:
                return None
            for line in lines[:18]:
                label = line.strip("<> ")
                candidate = label.casefold()
                if candidate == name or (
                    family == "spiritwrak" and re.fullmatch(r"[\w '’(),-]{3,60}", label)
                    and SequenceMatcher(None, name, candidate).ratio() >= 0.74
                ):
                    self._room = {"id": location.num, "label": label}
                    break
        except (AttributeError, IndexError, ValueError, RuntimeError):
            self._room = None
        return self._room

    def _record_event(self, kind, **fields):
        event = {"schema": "jericho-events/1.0", "seq": self._sequence, "kind": kind,
                 "env_id": self.instance["env_id"], "at": time.time(), **fields}
        try:
            with (self.output / "spectator.jsonl").open("ab") as stream:
                stream.write((json.dumps(event, ensure_ascii=True, allow_nan=False) + "\n").encode("utf-8"))
            self._sequence += 1
        except OSError:
            logging.getLogger(__name__).warning("Could not record a Jericho spectator event")

    def _publish(self):
        data = {
            "schema": "jericho-live/1.0",
            "env_id": self.instance["env_id"],
            "updated_at": time.time(),
            "done": self.final is not None,
            "final_steps": self.final["steps"] if self.final else None,
            "reason": self.final["reason"] if self.final else None,
            "success": self.final["success"] if self.final else None,
            "observation": self._snapshot,
        }
        target = self.output / "spectator.json"
        temporary = target.with_suffix(".tmp")
        try:
            temporary.write_text(json.dumps(data, allow_nan=False), encoding="utf-8")
            temporary.replace(target)
        except OSError:
            logging.getLogger(__name__).warning("Could not publish a Jericho spectator snapshot")


if __name__ == "__main__":
    # Use the pinned shared entry point with its own CLI, timers and collection hooks.
    server.Game = SpectatedGame
    server.main()
