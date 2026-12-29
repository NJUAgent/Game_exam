"""Validate current-state commands before the common server spends an action."""
import server


class GameBenchGame(server.Game):
    def submit(self, body):
        schema = self._spec.get("action_schema")
        if schema is None or self._observation is None:
            return super().submit(body)
        self._spec["action_schema"] = {
            **schema, "enum": [action["id"] for action in self._observation["legal_actions"]],
        }
        try:
            return super().submit(body)
        finally:
            self._spec["action_schema"] = schema


if __name__ == "__main__":
    server.Game = GameBenchGame
    server.main()
