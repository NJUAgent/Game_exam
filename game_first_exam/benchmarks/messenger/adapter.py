"""Preserve the original Stage 3 observation, action and reward interface."""
from importlib.metadata import version
from pathlib import Path
import random
from threading import Lock

from config_schema import ADAPTER_VERSION, validate_instance
from contracts import Transition
from encoding import state_hash
from instance_schema import CAPABILITIES, SPLITS


ACTION_NAMES = ("up", "down", "left", "right", "stay")
_RANDOM_LOCK = Lock()


class Adapter:
    def __init__(self, instance, assets=None):
        validate_instance(instance)
        for package, expected in instance["engine_versions"].items():
            if version(package) != expected:
                raise ValueError(f"MESSENGER dependency version mismatch: {package}")

        from messenger.envs.config import ACTIONS
        from messenger.envs.stage_three import StageThree

        self._actions = ACTIONS._asdict()
        if tuple(self._actions) != ACTION_NAMES:
            raise ValueError("unexpected upstream MESSENGER action names")
        self._env = StageThree(split=SPLITS[instance["env_id"]], shuffle_obs=True)
        # A filesystem's enumeration order must not affect frozen instances.
        self._env.init_states.sort(key=lambda path: Path(path).name)
        self._env.game_variants.sort(key=lambda variant: Path(variant.path).name)
        self._seed = instance["seed"]
        self._random = random.Random(self._seed)
        observation, manual = self._native_call(self._env.reset)
        self._env.env.game.set_seed(self._seed)
        self._manual = tuple(manual)
        self._observation = observation
        self._last_reward = 0.0
        self._terminated = False
        self._closed = False

    def _native_call(self, callback, *args):
        # Upstream uses the module-level RNG for scenario/manual sampling and layer shuffling.
        with _RANDOM_LOCK:
            previous = random.getstate()
            random.setstate(self._random.getstate())
            try:
                return callback(*args)
            finally:
                self._random.setstate(random.getstate())
                random.setstate(previous)

    def spec(self):
        return {
            "adapter_version": ADAPTER_VERSION,
            "capabilities": dict(CAPABILITIES),
            "action_schema": {"type": "string", "enum": list(ACTION_NAMES)},
            "observation": "Native manual, 10x10x5 entity array, and 10x10x1 avatar array.",
            "actions": "Each direction or stay advances one native tick.",
        }

    def observe(self):
        return {
            "manual": list(self._manual),
            "entities": self._observation["entities"].tolist(),
            "avatar": self._observation["avatar"].tolist(),
        }

    def step(self, action):
        if self._closed or self._terminated:
            raise ValueError("episode closed")
        if not isinstance(action, str) or action not in self._actions:
            raise ValueError("unknown MESSENGER action")
        observation, reward, done, _ = self._native_call(self._env.step, self._actions[action])
        self._observation = observation
        self._last_reward = float(reward)
        self._terminated = bool(done)
        return Transition(self._last_reward, terminated=self._terminated)

    def success(self):
        # The upstream evaluator defines a win as a native terminal transition with reward 1.
        return self._terminated and self._last_reward == 1.0

    def metrics(self):
        game = self._env.env.game
        return {
            "success": int(self.success()),
            "native_return": float(game.score),
            "native_steps": game.time,
            "native_last_reward": self._last_reward,
        }

    def fingerprint(self):
        env = self._env.env
        return state_hash({
            "seed": self._seed,
            "game": self._env.game,
            "variant": env.game_desc,
            "layout": env.level_desc,
            "observation": self.observe(),
            "metrics": self.metrics(),
            "terminated": self._terminated,
            "messenger_rng": self._random.getstate(),
            "vgdl_rng": env.game.random_generator.getstate(),
        })

    video_fps = 10

    def frame(self):
        return self._env.env.render(mode="rgb_array")

    def close(self):
        if not self._closed:
            self._closed = True
            if self._env.env.renderer is not None:
                self._env.env.close()


class ExamAdapter:
    """Each trusted step runs one native episode with a fresh callback process."""

    def __init__(self, instance, assets):
        from instance_schema import schedule_hash
        from evaluate import connect
        import program
        validate_instance(instance)
        for package, expected in instance["engine_versions"].items():
            if version(package) != expected:
                raise ValueError(f"Dependency version mismatch: {package}")
        self.instance = instance
        self._state = schedule_hash(instance)
        self._rows = []
        self._metrics = None
        self.path = Path(assets) / "results.jsonl"
        self._matches = program.run({**instance["schedule"], "seed": instance["seed"]}, connect)

    def spec(self):
        return {"adapter_version": ADAPTER_VERSION, "capabilities": CAPABILITIES,
                "action_schema": {"type": "string", "enum": ["evaluate"]}}

    def observe(self):
        return {"completed": len(self._rows), "episodes": self.instance["max_steps"]}

    def step(self, action):
        import hashlib
        import json
        from evaluate import programs
        from metric_rules import grade_rows
        if action != "evaluate":
            raise ValueError("Expected the next scheduled match")
        row = next(self._matches)
        row["program_sha256"], = programs
        if row["program_sha256"] != self.receipt:
            raise ValueError("The execution worker received a different submission")
        with self.path.open("a" if self._rows else "x") as f:
            print(json.dumps(row, allow_nan=False), file=f)
        self._rows.append(row)
        self._state = state_hash((self._state, row["seed"], row["trace"], row["program_sha256"]))
        done = len(self._rows) == self.instance["max_steps"]
        if done:
            self._metrics = grade_rows(self.instance, self._rows)
            self._metrics["evidence_sha256"] = hashlib.sha256(self.path.read_bytes()).hexdigest()
        rewards = row["rewards"]
        points = int(0.5 in rewards or 1 in rewards) + 2 * int(1 in rewards)
        return Transition(100 * points / (3 * self.instance["max_steps"]), terminated=done)

    def fingerprint(self):
        return self._state

    def frame(self):
        # The original verifier replays all native frames using the recorded VGDL RNG.
        return None

    def success(self):
        return self._metrics["exam_score"] == 100

    def metrics(self):
        return dict(self._metrics)

    def close(self):
        self._matches.close()
