import os
import shutil
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from native_game import HERE, NativeGame


# Inclusive rectangles in the native top-left coordinate system. The first
# two rooms share no geometry. Pendulum and gauntlet share their shelves.
SWITCHBACK = (
    (96, 0, 159, 104), (168, 0, 223, 104), (232, 0, 263, 104),
    (264, 0, 319, 104), (250, 120, 319, 223), (196, 120, 239, 223),
    (140, 120, 187, 223), (88, 120, 131, 223), (40, 120, 79, 223),
)
SHELVES = (
    (92, 0, 151, 72), (180, 0, 237, 72), (250, 0, 319, 72),
    (241, 80, 319, 143), (148, 80, 212, 143), (73, 80, 130, 143),
    (0, 154, 64, 223), (104, 154, 167, 223), (205, 154, 251, 223),
)

RELAY = (
    (126, 0, 170, 47), (231, 0, 275, 47),
    (174, 56, 218, 104), (70, 56, 114, 104),
    (92, 112, 136, 158), (215, 112, 259, 158),
    (210, 168, 254, 221), (133, 168, 177, 221), (66, 168, 110, 221),
)
UNDERTOW = (
    (125, 0, 168, 56), (42, 0, 85, 56),
    (95, 64, 138, 108), (186, 64, 229, 108),
    (177, 120, 220, 164), (58, 120, 101, 164),
    (75, 176, 118, 224), (142, 176, 185, 224), (215, 176, 258, 224),
)
NEEDLE = (
    (0, 99, 63, 131), (0, 34, 63, 68),
    (64, 60, 127, 100), (64, 146, 127, 180),
    (128, 110, 191, 146), (128, 32, 191, 68),
    (192, 63, 255, 103), (192, 134, 255, 169), (256, 67, 319, 103),
)
GATES = {
    "switchback": SWITCHBACK, "pendulum": SHELVES, "gauntlet": SHELVES,
    "relay": RELAY, "undertow": UNDERTOW, "needle": NEEDLE,
}


class Adapter(NativeGame):
    actions = ["wait", "left", "right", "flip", "flip-left", "flip-right"]

    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.gates = GATES[self.family]
        self.hits = []
        self.room = tempfile.TemporaryDirectory()
        levels = Path(self.room.name) / "levels"
        levels.mkdir()
        source = HERE / (self.family + ".vvvvvv")
        shutil.copy2(source, levels / source.name)
        data = ET.parse(source).find("Data")
        tiles = list(map(int, data.findtext("contents").strip(",").split(",")))
        self.map = ["".join({0: ".", 1: "#", 6: "^", 7: "v"}[t] for t in tiles[y:y+40]) for y in range(0, 1200, 40)]
        goal = data.find("edEntities/edentity[@t='9']")
        self.goal = [8*int(goal.get(k)) for k in ("x", "y")]
        self.start([os.getenv("VVVVVV_BIN", "/opt/vvvvvv/VVVVVV"), "-basedir", self.room.name,
                    "-assets", os.getenv("VVVVVV_DATA", "/opt/game/data.zip"), "-renderer", "software",
                    "-p", self.family], env={**os.environ, "SDL_VIDEODRIVER":"dummy", "SDL_AUDIODRIVER":"dummy"})

    def read(self):
        for line in self.proc.stdout:
            if line.startswith("EXAM "):
                x,y,vx,vy,ground,roof,gravity,dying,items,deaths,*objects = line.split()[1:]
                self.board = {"position":[int(x),int(y)], "velocity":[float(vx),float(vy)],
                    "ground":int(ground), "roof":int(roof), "gravity":int(gravity), "dying":int(dying),
                    "trinkets":int(items), "deaths":int(deaths), "objects":[list(map(int,s.split(","))) for s in objects]}
                return
        raise RuntimeError("VVVVVV closed before the next native input frame")

    def observe(self):
        return {**super().observe(), "tiles":self.map, "goal_px": self.goal,
                "gates": [list(rect) for rect in self.gates], "passed": len(self.hits),
                "progress": self.progress()}

    def progress(self):
        return (len(self.hits) + int(self.success())) / 10

    def play(self, action):
        mask = {"wait":0, "left":1, "right":2, "flip":4, "flip-left":5, "flip-right":6}[action]
        for subframe, key in enumerate((mask, mask & 3), 1):
            self.send(str(key))
            if self.board["dying"] > 0 or self.board["deaths"]:
                self.status = "LOSS"
                break
            if len(self.hits) < len(self.gates):
                x, y = self.board["position"]
                left, top, right, bottom = self.gates[len(self.hits)]
                if left <= x <= right and top <= y <= bottom:
                    self.hits.append(2 * self.tick + subframe)
            if self.board["trinkets"]:
                self.status = "WIN" if len(self.hits) == len(self.gates) else "LOSS"
                break

    def evidence(self):
        return {"progress": self.progress(), "gate_frames": list(self.hits),
                **{k: self.board[k] for k in ("dying", "deaths", "trinkets")}}

    def close(self):
        try:
            super().close()
        finally:
            self.room.cleanup()
