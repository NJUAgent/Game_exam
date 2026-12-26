"""Native POGEMA controls all transitions, observations, collisions and terminal metrics."""
import numpy as np
from pogema import GridConfig, pogema_v0
from contracts import Transition
from encoding import state_hash
from role_client import Roles


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        cfg = GridConfig(size=instance['size'], num_agents=instance['num_agents'], seed=instance['seed'])
        self.env = pogema_v0(cfg)
        self.views, _ = self.env.reset(seed=cfg.seed)
        self.arrivals = [None] * cfg.num_agents
        self.roles = Roles()
        self.tick = 0
        self.native = None
        self.policy_failed = False

    def spec(self):
        return {'adapter_version': '1.0.0', 'capabilities': self.instance['capabilities'],
                'action_schema': {'type': 'string', 'enum': ['advance']},
                'role_input': 'Own native 3 x 11 x 11 view: obstacles, occupancy, goal.'}

    def observe(self):
        return {'tick': self.tick}

    def step(self, action):
        if action != 'advance':
            raise ValueError('expected advance')
        moves = self.roles.actions(self.views, self.arrivals)
        self.views, rewards, terminated, truncated, infos = self.env.step(moves)
        self.tick += 1
        for i, reward in enumerate(rewards):
            if reward:
                self.arrivals[i] = self.tick
        end, limit = all(terminated), all(truncated)
        if end or limit:
            self.native = {k: float(infos[0]['metrics'][k]) for k in ('ISR', 'CSR', 'ep_length')}
        return Transition(float(sum(rewards)), end, limit)

    def success(self):
        return all(t is not None for t in self.arrivals)

    def metrics(self):
        count = sum(t is not None for t in self.arrivals)
        return {'ISR': count / len(self.arrivals), 'CSR': float(self.success()), 'arrival_steps': list(self.arrivals),
                'native': self.native, 'policy_failed': self.policy_failed, 'policy_sha256': self.roles.digest}

    def fingerprint(self):
        grid = self.env.unwrapped.grid
        return state_hash([grid.get_obstacles(), grid.get_agents_xy(), grid.get_targets_xy(), self.arrivals, self.tick])

    def frame(self):
        grid = self.env.unwrapped.grid
        board = np.where(grid.get_obstacles()[:, :, None] != 0, [48, 52, 62], [230, 234, 238]).astype(np.uint8)
        for i, (p, goal) in enumerate(zip(grid.get_agents_xy(), grid.get_targets_xy())):
            if self.arrivals[i] is None:
                board[tuple(goal)] = (97, 191, 129)
        for i, p in enumerate(grid.get_agents_xy()):
            if self.arrivals[i] is None:
                board[tuple(p)] = (46, 103, 205)
        return board.repeat(12, axis=0).repeat(12, axis=1)

    def close(self):
        self.env.close()
