"""Use TAG's current legal actions with the shared server's rejection accounting."""
import server


class TagGame(server.Game):
    def record_frame(self):
        if self.recorder.error:
            return
        try:
            super().record_frame()
        except OSError as exc:
            # Match Recorder's policy for encoding failures: retain the verdict and log the missing video.
            self.recorder.error = str(exc)

    def submit(self, body):
        schema = self._spec.get("action_schema")
        if schema is None or self._observation is None:
            return super().submit(body)
        self._spec["action_schema"] = {
            **schema, "enum": [action["id"] for action in self._observation["legal_actions"]]
        }
        try:
            return super().submit(body)
        finally:
            self._spec["action_schema"] = schema


if __name__ == "__main__":
    server.Game = TagGame
    server.main()
