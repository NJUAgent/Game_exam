"""One simultaneous TextCraft tick per public step."""

import json
import random
import uuid
from pathlib import Path
from unittest.mock import patch

import textcraft
from textcraft.agents.parsing import parse_complete_order_array
from textcraft.agents.scripted import make_scripted_agent
from textcraft.config.game_config import MAX_TICKS, StructureType
from textcraft.config.prompt import render_balance
from textcraft.engine import entities, map as terrain
from textcraft.engine.game import initialize_game
from textcraft.rendering.state_renderer import render_state

from contracts import Capabilities, Transition
from encoding import state_hash
from spectator import draw_match

ROOT = Path(textcraft.__file__).parent


class EntityIds:
    """A private ID stream leaves combat and bot randomness untouched."""

    def __init__(self, seed):
        self.rng = random.Random(seed)

    def uuid4(self):
        return uuid.UUID(int=self.rng.getrandbits(128), version=4)


class Adapter:
    def __init__(self, instance, assets=None):
        if textcraft.__version__ != instance["engine_version"] or MAX_TICKS != instance["max_steps"]:
            raise ValueError("TextCraft ruleset mismatch")
        self.opponent = instance["opponent"]
        seed = instance["seed"]
        self.bot = make_scripted_agent(self.opponent, seed=seed)
        self.ids = EntityIds(seed)
        data = json.loads((ROOT / "maps/pool" / (instance["env_id"] + ".json")).read_text())
        # Scope the replacement to the two native modules, never Python's uuid module.
        with patch.object(terrain, "uuid", self.ids), patch.object(entities, "uuid", self.ids):
            self.engine = initialize_game(data, seed=seed)
        self.state = self.engine.state
        self.malformed = False

    def spec(self):
        return {
            "adapter_version": "1.0.0",
            "capabilities": Capabilities(images=False, action_mode="text").to_dict(),
            "action_schema": {"type": "string", "pattern": r"(?s)\s*\[.*\]\s*", "max_length": 4096},
            "player_id": 1, "opponent": self.opponent, "map": self.state.map.name,
            "rules": render_balance((ROOT / "agents/system_prompt.md").read_text()),
        }

    def observe(self):
        return {"text": render_state(self.state, 1), "winner": self.state.winner,
                "malformed_orders": self.malformed}

    def step(self, action):
        if self.state.game_over:
            raise ValueError("Match already finished")
        orders = parse_complete_order_array(action)
        self.malformed = orders is None
        reply = self.bot.get_orders(self.state, 2)
        with patch.object(entities, "uuid", self.ids):
            self.engine.tick({1: orders or [], 2: reply})
        return Transition(float(self.success()), terminated=self.state.game_over)

    def success(self):
        return self.state.winner == 1

    def metrics(self):
        centers = [sum(s.structure_type == StructureType.COMMAND_CENTER and not s.is_dead
                       for s in p.structures) for p in self.state.players]
        return {"winner": self.state.winner, "ticks": self.state.tick, "win": int(self.success()),
                "opponent": self.opponent, "centers": centers}

    def fingerprint(self):
        return state_hash([self.state.model_dump(), self.engine.rng.getstate(),
                           self.bot.rng.getstate(), self.ids.rng.getstate(), self.opponent])

    def frame(self):
        return draw_match(self.state, self.opponent)

    def close(self):
        pass
