from native_game import HERE, NativeGame
from metric_rules import outcome


class Adapter(NativeGame):
    actions = (
        ["up", "left", "down", "right", "turn", "help"]
        + [f"move:{x}:{y}" for y in range(13) for x in range(13)]
        + [f"choices:{i}" for i in range(16)]
        + [f"fly:MT{i}" for i in range(51)]
        + ["item:" + k for k in ("centerFly", "earthquake", "upFly", "downFly",
                                  "bomb", "pickaxe", "bigKey", "superPotion")]
    )

    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.highest = 1
        self.start(["node", str(HERE / "engine.cjs")], encoding="utf-8")

    def play(self, action):
        if action not in self.actions or self.status != "PLAY":
            raise ValueError("Unexpected tower action")
        self.send(action)
        self.highest = max(self.highest, int(self.board["floor"][2:]))
        self.status = outcome({"family": self.family, **self.evidence()})

    def evidence(self):
        return {"highest": self.highest, "floor": self.board["floor"], "ending": self.board["ending"],
                **{k: self.board["hero"][k] for k in ("hp", "atk", "def")}}
