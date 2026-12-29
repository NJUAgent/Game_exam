"""Add state-local action validation to the shared synchronous server."""
import server


class OpenSpielGame(server.Game):
    def submit(self, body):
        # Use the shared request order (including cached retries) and rejection accounting.
        # The HTTP server is synchronous, so the temporary spec cannot leak through /spec.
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
    server.Game = OpenSpielGame
    server.main()
