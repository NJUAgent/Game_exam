"""Run one native Jericho episode without exposing emulator or walkthrough state."""
import hashlib
import importlib.metadata
import textwrap

import jericho
import numpy as np
from contracts import Capabilities, Transition
from encoding import state_hash
from PIL import Image, ImageDraw

# Printable ASCII makes the public length limit match Frotz's byte limit.
# Inform accepts chains and truncates dictionary words to nine characters.
# Frotz interprets backslashes as input escapes before parsing the command.
ACTION_PATTERN = (
    r"(?ai)(?=.*[!-~])(?! *(?:q|die|about|author|credits?|info|help|hints?|clues?|menu|walkthrou(?:gh)?|walkthru)\b)"
    r"(?!.*[.,;\[\]\\])(?!.*\btranscrip)"
    r"(?!.*\b(?:then|reset|restart|restar|undo|save|restore|restor|quit|"
    r"noscript|unscript|script|recording|replay|debug|trace)\b)[ -~]+"
)


class Adapter:
    def __init__(self, instance, assets):
        for name, version in instance["engine_versions"].items():
            if importlib.metadata.version(name) != version:
                raise ValueError(f"version mismatch: {name}")
        rom = assets / instance["rom"]
        self.rom_sha256 = hashlib.sha256(rom.read_bytes()).hexdigest()
        if self.rom_sha256 != instance["rom_sha256"]:
            raise ValueError("Jericho ROM digest mismatch")
        self.env = jericho.FrotzEnv(str(rom), seed=instance["seed"])
        if not self.env.is_fully_supported or self.env.get_max_score() != instance["max_score"]:
            self.env.close()
            raise ValueError("unsupported Jericho ROM or wrong maximum score")
        self.feedback, self.info = self.env.reset()
        if self.info["seed"] != instance["seed"] or self.info["score"] != instance["initial_score"]:
            self.env.close()
            raise ValueError("unexpected Jericho starting seed or score")
        self.initial_score = self.info["score"]
        self.max_score = instance["max_score"]
        self.calls = 0

    def spec(self):
        return {
            "adapter_version": "1.0.0",
            "capabilities": Capabilities(images=False, action_mode="text", native_truncation=False).to_dict(),
            "action_schema": {"type": "string", "max_length": 198, "pattern": ACTION_PATTERN},
            "observation": "cached native opening text or most recent parser feedback",
            "commands": "One printable ASCII parser command; controls, hints and chaining are unavailable.",
        }

    def observe(self):
        return {"feedback": self.feedback}

    def step(self, action):
        self.feedback, reward, done, self.info = self.env.step(action)
        self.calls += 1
        return Transition(reward, bool(done), False)

    def success(self):
        return self.env.victory()

    def metrics(self):
        score = self.info["score"]
        return {"score": score, "initial_score": self.initial_score, "max_score": self.max_score,
                "normalized_score": 100 * max(0, score - self.initial_score) / (self.max_score - self.initial_score),
                "won": int(self.success()), "game_over": int(self.env.game_over()), "native_moves": self.info["moves"]}

    def fingerprint(self):
        ram, stack, *registers = self.env.get_state()
        return state_hash((self.rom_sha256, ram.tobytes(), stack.tobytes(), registers, self.calls, self.feedback))

    def frame(self):
        canvas = Image.new("RGB", (960, 640), (245, 246, 248))
        header = f"Jericho | action {self.calls} | native score {self.info['score']}/{self.max_score}"
        text = self.feedback.encode("ascii", errors="replace").decode("ascii")
        lines = [line for row in text.splitlines() for line in (textwrap.wrap(row, width=140) or [""])]
        ImageDraw.Draw(canvas).multiline_text((20, 18), "\n".join([header, "", *lines[:43]]), fill=(20, 25, 35))
        return np.asarray(canvas)

    def close(self):
        self.env.close()
