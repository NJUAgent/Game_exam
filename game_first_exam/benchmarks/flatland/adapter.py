"""Expose the rail graph and train configurations to a central dispatcher."""
import numpy as np
from flatland.envs.malfunction_generators import MalfunctionParameters, ParamMalfunctionGen
from flatland.envs.rail_env import RailEnv
from flatland.envs.rail_env_action import RailEnvActions
from flatland.envs.rail_generators import sparse_rail_generator
from flatland.envs.line_generators import sparse_line_generator

from contracts import Capabilities, Transition
from encoding import state_hash
from spectator import draw
from service_rules import CONTRACTS, Schedule, efficiency, met


def pose(config):
    (row, col), direction = config
    return [int(row), int(col), int(direction)]


class Adapter:
    def __init__(self, instance, assets=None):
        self.contract = CONTRACTS.get(instance["family"])
        self.schedule = Schedule(self.contract) if self.contract else None
        if self.contract:
            n = self.contract["train_count"]
        else:
            n = {"commuter": 3, "express": 8, "junction": 14, "rushhour": 22, "terminal": 32}[instance["family"]]
        seed = instance["seed"]
        options = {}
        if self.contract and self.contract.get("breakdowns"):
            parameters = MalfunctionParameters(*self.contract["breakdowns"])
            options["malfunction_generator"] = ParamMalfunctionGen(parameters)
        self.env = RailEnv(width=32, height=32, number_of_agents=n, random_seed=seed,
                           rail_generator=sparse_rail_generator(max_num_cities=3, grid_mode=True),
                           line_generator=sparse_line_generator(), **options)
        self.env.reset(random_seed=seed)
        self.tick = 0
        self.graph = []
        rail = self.env.rail
        for r, c in zip(*np.nonzero(rail.grid)):
            for direction in range(4):
                config = ((int(r), int(c)), direction)
                if not any(rail.get_transitions(config)):
                    continue
                for move in (1, 2, 3):
                    edge = rail.apply_action_independent(RailEnvActions.from_value(move), config)
                    if edge:
                        self.graph.append([*pose(config), move, *pose(edge[0])])

    def spec(self):
        n = len(self.env.agents)
        service = {"service": self.contract} if self.contract else {}
        return {**service, "adapter_version": "1.0.0", "capabilities": Capabilities(False, "text").to_dict(),
                "action_schema": {"type": "string", "pattern": f"[0-4]{{{n}}}"},
                "edges": self.graph, "deadline": int(self.env._max_episode_steps)}

    def observe(self):
        trains = []
        for agent in self.env.agents:
            trains.append({"start": pose(agent.initial_configuration), "state": agent.state.name,
                           "position": pose(agent.current_configuration) if agent.current_configuration else None,
                           "goal": list(map(int, agent.waypoints[-1][0].position)), "departure": int(agent.earliest_departure)})
            if self.contract and self.contract.get("breakdowns"):
                trains[-1]["remaining_repair_ticks"] = int(agent.malfunction_handler.malfunction_down_counter)
        observation = {"tick": self.tick, "trains": trains}
        if self.schedule:
            observation.update(self.schedule.evidence())
        return observation

    def step(self, action):
        commands = {i: RailEnvActions.from_value(int(a)) for i, a in enumerate(action)}
        _, rewards, done, _ = self.env.step(commands)
        self.tick += 1
        if self.schedule:
            self.schedule.update(self.tick, self.observe()["trains"])
        return Transition(float(sum(rewards.values())), terminated=bool(done["__all__"]))

    def success(self):
        arrived = all(a.state.name == "DONE" for a in self.env.agents)
        return arrived and (self.schedule is None or met(self.contract, self.schedule.evidence()))

    def metrics(self):
        service = self.schedule.evidence() if self.schedule else {}
        if self.contract and "due_ticks" in self.contract:
            service.update(efficiency(self.contract, service))
        return {**service, "win": int(self.success()), "arrivals": [a.state.name == "DONE" for a in self.env.agents],
                "tick": self.tick, "deadline": int(self.env._max_episode_steps)}

    def fingerprint(self):
        parts = [self.graph, self.observe(), self.metrics()]
        if self.contract:
            parts.append(self.contract)
        return state_hash(parts)

    def frame(self):
        return draw(self.graph, self.observe(), self.metrics())

    def close(self):
        pass
