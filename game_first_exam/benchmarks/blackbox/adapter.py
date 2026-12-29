"""Map Black Box probes and guesses to ordinary native clicks."""
from puzzle_adapter import PuzzleAdapter, coord_pattern


class Adapter(PuzzleAdapter):
    native_name = "blackbox"
    actions = "probe PORT, mark X Y, check"
    goal = "Find a placement of balls consistent with the native laser puzzle."

    def metrics(self):
        metrics = super().metrics()
        return {**metrics, "normalized_score": 100 * metrics["success"]}

    def ports(self):
        w, h = self.width, self.height
        return ([(x, 0) for x in range(1, w + 1)]
                + [(w + 1, y) for y in range(1, h + 1)]
                + [(x, h + 1) for x in range(w, 0, -1)]
                + [(0, y) for y in range(h, 0, -1)])

    def action_pattern(self):
        return (f"probe {coord_pattern(len(self.ports()))}|"
                f"mark {coord_pattern(self.width)} {coord_pattern(self.height)}|check")

    def play(self, command, *coords):
        if command == "probe":
            self.click(*self.ports()[coords[0]])
        elif command == "mark":
            self.click(coords[0] + 1, coords[1] + 1)
        else:
            self.click(0, 0)

    def public_board(self, state):
        w, h = self.width, self.height
        grid = state["grid"]
        labels = []
        for x, y in self.ports():
            value = grid[y * (w + 2) + x]
            labels.append("R" if value & 0x1000 else "H" if value & 0x2000 else value or None)
        return {
            "width": w, "height": h,
            "ball_range": [state["minballs"], state["maxballs"]],
            "marks": [[x, y] for y in range(h) for x in range(w)
                      if grid[(y + 1) * (w + 2) + x + 1] & 2],
            "ports": labels,
            "check_feedback": [i for i, result in enumerate(state["exits"])
                               if result != 0xffffffff and result & 0x4800],
        }
