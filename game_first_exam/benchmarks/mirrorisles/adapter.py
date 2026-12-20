from native_game import HERE, NativeGame


class Adapter(NativeGame):
    actions = ["up", "left", "down", "right", "swap"]

    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        board = self.family if self.family.startswith("isle") else str(HERE / (self.family + ".txt"))
        self.start(["node", str(HERE / "engine.cjs"), board])

    def play(self, action):
        self.send(str(self.actions.index(action)))
        if self.board["won"]:
            self.status = "WIN"

    def evidence(self):
        cells = [c for row in self.board["cells"] for c in row]
        return {"players": sum("P" in c for c in cells), "targets": sum("o" in c for c in cells),
                "covered": sum("P" in c and "o" in c for c in cells)}
