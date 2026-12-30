"""GameDojo web-game boss fight behind the Game Exam adapter contract."""
import bossbench
from bossbench.compact import make_compact_env
from bossbench.policy_env import make_policy_env
from contracts import Capabilities, Transition
from encoding import png, state_hash

COMPACT_PATTERN = r"^[a-z]+=[a-z0-9_]+(\s*;\s*[a-z]+=[a-z0-9_]+)*$"
KEYMOUSE_PATTERN = r"^<\|action_start\|> .+ <\|action_end\|>$"


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        if instance["action_mode"] == "compact":
            self.env = make_compact_env(
                instance["case_id"],
                time_mode=instance["time_mode"],
                difficulty=instance["difficulty"],
            )
        else:
            self.env = make_policy_env(
                instance["case_id"],
                time_mode=instance["time_mode"],
                difficulty=instance["difficulty"],
            )
        self.obs, self.info = self.env.reset(seed=instance["seed"])
        self._trace = []

    def spec(self):
        compact = self.instance["action_mode"] == "compact"
        extra = {"compact_actions": self.env.compact_spec.table()} if compact else \
            {"controls": self.env.unwrapped.manual()["controls"]}
        return {
            "adapter_version": "1.0.0",
            "capabilities": Capabilities(images=True, action_mode="text", native_truncation=True).to_dict(),
            "action_schema": {"type": "string",
                              "pattern": COMPACT_PATTERN if compact else KEYMOUSE_PATTERN,
                              "max_length": 256},
            "observation": "Native 854x480 RGB image returned by reset/step, PNG transport only.",
            **extra,
        }

    def observe(self):
        return {"image_png_base64": png(self.obs)}

    def step(self, action):
        self.obs, reward, terminated, truncated, self.info = self.env.step(action)
        self._trace.append((action, float(reward), self.fingerprint()))
        return Transition(float(reward), bool(terminated), bool(truncated))

    def success(self):
        return self.info.get("outcome") == "win"

    def metrics(self):
        # The verifier receives these raw HP values only after collection.
        snap = self.env.unwrapped.snap
        hp, maximum = snap["boss_hp"], snap["boss_max_hp"]
        v = self.env.unwrapped.verifier()
        return {"win": int(v["win"]), "boss_damage": v["boss_damage"],
                "outcome": v["outcome"], "seconds": v["seconds"],
                "player_hp": v["player_hp"], "boss_hp": hp, "boss_max_hp": maximum,
                "trace_sha256": state_hash([self._trace, hp, maximum])}

    def fingerprint(self):
        return state_hash(self.env.unwrapped.snap["state"])

    def frame(self):
        return self.obs

    def close(self):
        self.env.close()
