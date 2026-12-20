"""Native process lifecycle and the standard game interface."""
import json
import subprocess
from pathlib import Path

from contracts import Capabilities, Transition
from encoding import state_hash
from spectator import draw
from metric_rules import score

HERE = Path(__file__).resolve().parent


class NativeGame:
    def start(self, command, **options):
        self.proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     text=True, **options)
        self.tick = 0
        self.status = "PLAY"
        self.read()

    def read(self):
        line = self.proc.stdout.readline()
        if not line:
            raise RuntimeError("Game engine ended before returning a state")
        self.board = json.loads(line)

    def send(self, command):
        self.proc.stdin.write(command + "\n")
        self.proc.stdin.flush()
        self.read()

    def step(self, action):
        before = score(self.evidence())
        self.play(action)
        self.tick += 1
        return Transition(score(self.evidence()) - before, self.status != "PLAY")

    def observe(self):
        return {**self.board, "status": self.status, "tick": self.tick}

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": self.actions}}

    def fingerprint(self):
        return state_hash([self.family, self.observe()])

    def success(self):
        return self.status == "WIN"

    def metrics(self):
        return {"score": score(self.evidence()), "win": int(self.success()), "status": self.status, "tick": self.tick,
                "family": self.family, **self.evidence()}

    def frame(self):
        return draw(self.observe())

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.proc.terminate()
            self.proc.wait(timeout=5)
        self.proc.stdout.close()
