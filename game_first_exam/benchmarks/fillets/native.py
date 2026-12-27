"""Build a private level script with the documented native room API."""
import os
import subprocess
import tempfile
from pathlib import Path


def level(rows, weights):
    assert len(set(map(len, rows))) == 1
    code = ['file_include("script/share/level_creation.lua")',
            'file_include("script/share/prog_compatible.lua")',
            'file_include("script/share/prog_save.lua")',
            f'createRoom({len(rows[0])}, {len(rows)}, "images/hole/pozadi.png")']
    for char, kind in zip("#sbABCDEFGH", ["item_fixed", "fish_small", "fish_big", *weights]):
        cells = [(x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c == char]
        xs, ys = zip(*cells)
        shape = "\n".join("".join("X" if (x, y) in cells else "." for x in range(min(xs), max(xs)+1))
                          for y in range(min(ys), max(ys)+1))
        code.append(f'local m = addModel("{kind}", {min(xs)}, {min(ys)}, [[{shape}]])')
        if char in "sb":
            code.append('m:setGoal("goal_escape")')
    return "\n".join(code) + "\n"


class Native:
    def __init__(self, rows, weights):
        self.tmp = tempfile.TemporaryDirectory()
        script = Path(self.tmp.name) / "script/exam/init.lua"
        script.parent.mkdir(parents=True)
        script.write_text(level(rows, weights))
        self.proc = subprocess.Popen(
            ["exam-fillets", "systemdir=/usr/share/games/fillets-ng", "userdir=" + self.tmp.name,
             "replay_level=exam", "strict_rules=1", "sound=0"],
            env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.state = self.read()

    def read(self):
        for line in self.proc.stdout:
            if line.startswith("@exam "):
                data = list(map(int, line.split()[1:]))
                break
        else:
            raise RuntimeError("Fish Fillets NG closed before sending a frame")
        grid = []
        for line in self.proc.stdout:
            if line.strip() == "@end":
                return {"grid": grid, "solved": data[0], "solvable": data[1], "moved": data[2],
                        "small": data[3:6], "big": data[6:9]}
            grid.append(line.strip())
        raise RuntimeError("Incomplete Fish Fillets NG frame")

    def step(self, key):
        self.proc.stdin.write(key + "\n")
        self.proc.stdin.flush()
        self.state = self.read()

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
        self.tmp.cleanup()
