"""Game Exam adapter for the native Overcooked-AI kitchen."""
from importlib.metadata import version

import numpy as np
import pygame
from contracts import Capabilities, Transition
from encoding import state_hash
from overcooked_ai_py.agents.agent import GreedyHumanModel
from overcooked_ai_py.mdp.actions import Action, Direction
from overcooked_ai_py.mdp.overcooked_env import OvercookedEnv
from overcooked_ai_py.mdp.overcooked_mdp import OvercookedGridworld
from overcooked_ai_py.planning.planners import MediumLevelActionManager, NO_COUNTERS_PARAMS
from overcooked_ai_py.visualization.state_visualizer import StateVisualizer

ACTIONS = {"north": Direction.NORTH, "south": Direction.SOUTH,
           "east": Direction.EAST, "west": Direction.WEST,
           "wait": Action.STAY, "interact": Action.INTERACT}


class Adapter:
    def __init__(self, instance, assets=None):
        if version("overcooked-ai") != instance["engine_version"]:
            raise ValueError("Overcooked-AI version mismatch")
        self.instance = instance
        self.partner_rng = np.random.RandomState(instance["seed"]).get_state()
        self.mdp = OvercookedGridworld.from_layout_name(instance["env_id"])
        self.env = OvercookedEnv.from_mdp(self.mdp, horizon=instance["native_max_steps"], info_level=0)
        self.partner = None
        if instance["control"] == "single":
            manager = MediumLevelActionManager(self.mdp, NO_COUNTERS_PARAMS)
            self.partner = GreedyHumanModel(manager)
            self.partner.set_agent_index(1)
        self.renderer = StateVisualizer(tile_size=48, is_rendering_hud=False)
        self.total_return = 0.0
        self.deliveries = 0

    def spec(self):
        options = list(ACTIONS) if self.partner else [
            f"{first},{second}" for first in ACTIONS for second in ACTIONS]
        return {"adapter_version": "1.0.0",
                "capabilities": Capabilities(images=False, action_mode="enum", native_truncation=True).to_dict(),
                "action_schema": {"type": "string", "enum": options},
                "terrain": ["".join(row) for row in self.mdp.terrain_mtx],
                "control": self.instance["control"],
                "target_deliveries": self.instance["target_deliveries"]}

    def observe(self):
        state = self.env.state
        return {"timestep": state.timestep, "players": [player.to_dict() for player in state.players],
                "objects": [state.objects[pos].to_dict() for pos in sorted(state.objects)],
                "deliveries": self.deliveries}

    def step(self, action):
        if self.partner:
            process_rng = np.random.get_state()
            try:
                np.random.set_state(self.partner_rng)
                partner_action, _ = self.partner.action(self.env.state)
                self.partner_rng = np.random.get_state()
            finally:
                np.random.set_state(process_rng)
            joint_action = (ACTIONS[action], partner_action)
        else:
            joint_action = tuple(ACTIONS[name] for name in action.split(","))
        _, reward, done, info = self.env.step(joint_action)
        self.deliveries += sum(int(value > 0) for value in info["sparse_r_by_agent"])
        self.total_return += float(reward)
        truncated = bool(done and self.env.state.timestep >= self.env.horizon)
        return Transition(float(reward), bool(done and not truncated), truncated)

    def success(self):
        return self.deliveries >= self.instance["target_deliveries"]

    def metrics(self):
        return {"success": int(self.success()), "native_return": self.total_return,
                "deliveries": self.deliveries}

    def fingerprint(self):
        return state_hash({"state": self.env.state.to_dict(), "partner_rng": self.partner_rng,
                           "partner_previous": (None if not self.partner or self.partner.prev_state is None
                                                else self.partner.prev_state.to_dict())})

    def frame(self):
        surface = self.renderer.render_state(self.env.state, self.mdp.terrain_mtx)
        return np.ascontiguousarray(pygame.surfarray.array3d(surface).transpose(1, 0, 2))

    def close(self):
        pass
