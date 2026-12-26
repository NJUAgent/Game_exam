"""Simulation-only reference entry. Uses the same public inputs as the agent."""
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation
from lsy_drone_racing.control import Controller


class Racer(Controller):
    def __init__(self, obs, info, config):
        self.start = obs["pos"].copy()
        self.tick = 0
        self.seen = None
        self.paths = None

    def compute_control(self, obs, info=None):
        seen = tuple(obs["gates_visited"])
        if self.seen != seen:
            self.seen = seen
            xyz = obs["gates_pos"]
            normal = Rotation.from_quat(obs["gates_quat"]).as_matrix()[:, :, 0]
            points = [self.start, [-1.15, .48, .57], [-.26, .30, .70]]
            for i, gate in enumerate(obs["gate_sequence"]):
                p = xyz[gate]
                n = normal[gate]
                if i == 1:
                    points.append([1.43, -.04, .98])
                if i == 3:
                    points.extend([[-1.22, -.68, 1.03], [-.81, -1.16, 1.18], [-.42, -1.19, 1.2]])
                if i == 4:
                    points.extend([[1.34, -.59, 1.2], [1.44, .04, 1.2]])
                points.extend([p - (.19 if i == 3 else .30)*n, p, p + (.21 if i == 2 else .34)*n])
            lengths = np.linalg.norm(np.diff(points, axis=0), axis=1)
            if self.paths is None:
                self.times = np.r_[0, np.cumsum(np.maximum(lengths, .25))] / .57
            self.paths = CubicSpline(self.times, points, bc_type="clamped")
        t = min(self.tick / 50, self.times[-1])
        return np.r_[self.paths(t), self.paths(t, 1), self.paths(t, 2),
                     0., 0., 0., 1., 0., 0., 0.].astype(np.float32)

    def step_callback(self, action, obs, reward, terminated, truncated, info):
        self.tick += 1
        return False
