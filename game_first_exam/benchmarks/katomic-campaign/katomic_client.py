"""Convenience methods over the standard, step-checked campaign protocol."""
from game_client import GameClient as StandardClient


class GameClient(StandardClient):
    def levels(self):
        state = self.observe()["observation"]
        return {n: "completed" if n in state["completed"] else "visited" if n in state["visited"] else "new"
                for n in range(1, state["level_count"] + 1)}

    def progress(self):
        view = self.observe()
        state = view["observation"]
        return {"level": state["level"], "completed": state["completed"], "total": state["level_count"],
                "count": len(state["completed"]), "step": view["step"], "done": view["done"],
                "time_left_s": view["time_left_s"]}

    def _navigate(self, action, expected_step):
        if expected_step is None:
            expected_step = self.status()["step"]
        return self.step(action, expected_step)

    def select_level(self, number, expected_step=None):
        return self._navigate(f"SELECT {number}", expected_step)

    def skip(self, expected_step=None):
        return self._navigate("SKIP", expected_step)

    def restart(self, expected_step=None):
        return self._navigate("RESTART", expected_step)
