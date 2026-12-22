"""Thin Animal-AI adapter: custom Animal-AI YAML scenarios on the v4.4.0 Unity binary.

The adapter launches the pinned Animal-AI Unity environment (Python package
animalai==6.2.0, binary v4.4.0 with the package-pinned SHA-256 download) under
Xvfb, exposes the camera image plus native rays/position/velocity/health, and
submits one of the nine native discrete movement/turn actions.  All four exam
arenas are custom frozen YAML scenes built from native Animal-AI objects; task
progress (goal/bad reward, button, checkpoint, elevation) is validated by the
adapter and metric_rules, not only by the native terminated flag.
"""
import hashlib
import importlib.metadata
import math
import os
import sys
from pathlib import Path

import numpy as np
from contracts import Capabilities, Transition
from encoding import png, state_hash

ENGINE_COMMIT = 'a6404f8211379eaf9ad19b44b17944354986079c'
ACTIONS = ['noop', 'left', 'right', 'forward', 'forward_left', 'forward_right',
           'backward', 'backward_left', 'backward_right']
CODES = {
    'noop': [0, 0], 'left': [0, 1], 'right': [0, 2],
    'forward': [1, 0], 'forward_left': [1, 1], 'forward_right': [1, 2],
    'backward': [2, 0], 'backward_left': [2, 1], 'backward_right': [2, 2],
}
YAMLS = {
'goal-easy': '''!ArenaConfig
arenas:
  0: !Arena
    timeLimit: 5000
    passMark: 0
    items:
    - !Item
      name: Agent
      positions:
      - !Vector3 {x: 20, y: 0, z: 15}
      rotations: [0]
    - !Item
      name: GoodGoal
      positions:
      - !Vector3 {x: 20, y: 0, z: 28}
      sizes:
      - !Vector3 {x: 1, y: 1, z: 1}
''',
'ramp-medium': '''!ArenaConfig
arenas:
  0: !Arena
    timeLimit: 5000
    passMark: 0
    items:
    - !Item
      name: Agent
      positions:
      - !Vector3 {x: 20, y: 0, z: 16}
      rotations: [0]
    - !Item
      name: Ramp
      positions:
      - !Vector3 {x: 20, y: 0, z: 22}
      sizes:
      - !Vector3 {x: 4, y: 2.0, z: 8}
      rotations: [180]
    - !Item
      name: Wall
      positions:
      - !Vector3 {x: 20, y: 1.0, z: 28}
      sizes:
      - !Vector3 {x: 6, y: 2.0, z: 6}
      rotations: [0]
    - !Item
      name: GoodGoal
      positions:
      - !Vector3 {x: 20, y: 2.5, z: 25.5}
      sizes:
      - !Vector3 {x: 1, y: 1, z: 1}
''',
'detour-hard': '''!ArenaConfig
arenas:
  0: !Arena
    timeLimit: 5000
    passMark: 0
    items:
    - !Item
      name: Agent
      positions:
      - !Vector3 {x: 20, y: 0, z: 14}
      rotations: [0]
    - !Item
      name: Wall
      positions:
      - !Vector3 {x: 20, y: 0, z: 21}
      sizes:
      - !Vector3 {x: 8, y: 2, z: 1.5}
      rotations: [0]
    - !Item
      name: Wall
      positions:
      - !Vector3 {x: 20, y: 0, z: 27}
      sizes:
      - !Vector3 {x: 8, y: 2, z: 1.5}
      rotations: [0]
    - !Item
      name: WallTransparent
      positions:
      - !Vector3 {x: 25, y: 0, z: 22}
      sizes:
      - !Vector3 {x: 0.5, y: 2, z: 4}
      rotations: [0]
    - !Item
      name: GoodGoal
      positions:
      - !Vector3 {x: 28, y: 0, z: 30}
      sizes:
      - !Vector3 {x: 1, y: 1, z: 1}
    - !Item
      name: BadGoal
      positions:
      - !Vector3 {x: 17, y: 0, z: 24}
      sizes:
      - !Vector3 {x: 1, y: 1, z: 1}
''',
'button-expert': '''!ArenaConfig
arenas:
  0: !Arena
    timeLimit: 5000
    passMark: 0
    items:
    - !Item
      name: Agent
      positions:
      - !Vector3 {x: 20, y: 0, z: 20}
      rotations: [0]
    - !Item
      name: SpawnerButton
      positions:
      - !Vector3 {x: 20, y: 0, z: 24}
      moveDurations: [0.1]
      resetDurations: [1.0]
      rewardNames: ["GoodGoal", "BadGoal", "GoodGoalMulti"]
      rewardWeights: [100, 0, 0]
      spawnProbability: 1.0
      maxRewardCounts: [-1, -1, -1]
      rewardSpawnPos: !Vector3 {x: 20, y: 0, z: 20.5}
      spawnedRewardSize: !Vector3 {x: 1, y: 1, z: 1}
    - !Item
      name: BadGoal
      positions:
      - !Vector3 {x: 16.5, y: 0, z: 26}
      sizes:
      - !Vector3 {x: 1, y: 1, z: 1}
''',
}
BUTTON_POS = (20.0, 24.0)
CHECKPOINT_Z = 24.0


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for name, version in instance['engine_versions'].items():
            if importlib.metadata.version(name) != version:
                raise ValueError('animalai dependency version mismatch: ' + name)
        commit_file = Path(os.environ.get('ANIMALAI_COMMIT_FILE', '/srv/animalai_commit.txt'))
        if not commit_file.is_file() or commit_file.read_text().strip() != ENGINE_COMMIT:
            raise ValueError('animalai source commit pin mismatch; start with the pinned simulator source')
        self.family = instance['family']
        if self.family not in YAMLS:
            raise ValueError('unsupported Animal-AI family')
        self.seed = int(instance.get('seed', 0))
        self.max_steps = int(instance['native_max_steps'])
        self.resolution = int(instance.get('camera_resolution', 84))
        self.goal_threshold = float(instance.get('goal_reward_threshold', 0.5))
        self.bad_threshold = float(instance.get('bad_reward_threshold', -0.5))
        self.min_elevation = instance.get('min_elevation')
        self.require_button = bool(instance.get('require_button', False))
        self.require_checkpoint = bool(instance.get('require_checkpoint', False))
        self.scenario_yaml = YAMLS[self.family]
        scenario_path = Path('/tmp') / ('animalai-exam-%s.yaml' % self.family)
        scenario_path.write_text(self.scenario_yaml, encoding='utf-8')
        from animalai.environment import AnimalAIEnvironment
        from animalai.wrappers.animalai_gymnasium import AnimalAIGymnasiumWrapper

        self._env = AnimalAIEnvironment(
            base_port=5005,
            arenas_configurations=str(scenario_path),
            play=False,
            useCamera=True,
            resolution=self.resolution,
            grayscale=False,
            useRayCasts=True,
            raysPerSide=2,
            rayMaxDegrees=60,
            no_graphics=False,
            seed=self.seed,
            targetFrameRate=-1,
            timeout=120,
        )
        self._w = AnimalAIGymnasiumWrapper(self._env, include_camera=True, include_rays=True)
        obs, info = self._w.reset()
        self.obs = obs
        self.steps = 0
        self.total_reward = 0.0
        self.position = np.asarray(obs['position'], dtype=float)
        self.velocity = np.asarray(obs['velocity'], dtype=float)
        self.health = float(obs['health'])
        self.goal_collected = False
        self.bad_collected = False
        self.goal_step = None
        self.bad_step = None
        self.button_reached = False
        self.button_step = None
        self.checkpoint_passed = False
        self.checkpoint_step = None
        self.max_elevation = float(self.position[1])
        self.min_reward = 0.0
        self.success_flag = False
        self.ended = False
        self.native_done = False
        self.native_terminated = False
        self.native_truncated = False
        self.terminated = False
        self.truncated = False
        self._camera = self._camera_rgb(obs)
        self._last_action = None

    def _camera_rgb(self, obs):
        cam = np.asarray(obs['camera'])
        if cam.ndim == 3 and cam.shape[0] in (1, 3):
            cam = np.transpose(cam, (1, 2, 0))
        elif cam.ndim == 2:
            cam = np.repeat(cam[:, :, None], 3, axis=2)
        if cam.shape[-1] == 1:
            cam = np.repeat(cam, 3, axis=2)
        if cam.max() <= 1.5:
            cam = cam * 255.0
        return np.ascontiguousarray(np.clip(cam, 0, 255).astype(np.uint8))

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=True, action_mode='enum',
                                             native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'enum': list(ACTIONS), 'max_length': 20},
                'observation': 'Live Animal-AI camera PNG (84x84) plus native raycasts, position, velocity, health and task progress.'}

    def _static_state(self):
        return {'adapter': 'animalai', 'family': self.family, 'native_env_id': self.instance['native_env_id'],
                'seed': self.seed, 'resolution': self.resolution,
                'scenario_sha256': hashlib.sha256(self.scenario_yaml.encode('utf-8')).hexdigest(),
                'actions': list(ACTIONS), 'engine_commit': ENGINE_COMMIT}

    def _progress(self):
        data = {'goal_collected': bool(self.goal_collected), 'bad_collected': bool(self.bad_collected),
                'max_elevation': float(self.max_elevation)}
        if self.family == 'ramp-medium':
            data['min_elevation'] = self.min_elevation
        if self.family == 'detour-hard':
            data['checkpoint_passed'] = bool(self.checkpoint_passed)
        if self.family == 'button-expert':
            data['button_reached'] = bool(self.button_reached)
        return data

    def observe(self):
        data = {'image_png_base64': png(self._camera),
                'image_height': int(self._camera.shape[0]),
                'image_width': int(self._camera.shape[1]),
                'rays': [float(x) for x in np.asarray(self.obs['rays']).reshape(-1)],
                'position': [float(x) for x in self.position],
                'velocity': [float(x) for x in self.velocity],
                'health': float(self.health),
                'steps_left': max(0, self.max_steps - self.steps)}
        data.update(self._progress())
        return data

    def _update_progress(self, reward):
        pos = np.asarray(self.obs['position'], dtype=float)
        vel = np.asarray(self.obs['velocity'], dtype=float)
        self.position = pos
        self.velocity = vel
        self.health = float(self.obs['health'])
        self._camera = self._camera_rgb(self.obs)
        self.max_elevation = max(self.max_elevation, float(pos[1]))
        self.min_reward = min(self.min_reward, reward)
        if reward >= self.goal_threshold and not self.goal_collected:
            self.goal_collected = True
            self.goal_step = self.steps
        if reward <= self.bad_threshold and not self.bad_collected:
            self.bad_collected = True
            self.bad_step = self.steps
        if self.family == 'button-expert' and not self.button_reached:
            if math.hypot(float(pos[0]) - BUTTON_POS[0], float(pos[2]) - BUTTON_POS[1]) < 1.7:
                self.button_reached = True
                self.button_step = self.steps
        if self.family == 'detour-hard' and not self.checkpoint_passed:
            if float(pos[2]) >= CHECKPOINT_Z:
                self.checkpoint_passed = True
                self.checkpoint_step = self.steps

    def _success_condition(self):
        if self.bad_collected:
            return False
        if not self.goal_collected:
            return False
        if self.family == 'goal-easy':
            return True
        if self.family == 'ramp-medium':
            return self.min_elevation is None or self.max_elevation >= float(self.min_elevation)
        if self.family == 'detour-hard':
            return self.checkpoint_passed and self.checkpoint_step is not None and self.goal_step is not None and self.checkpoint_step <= self.goal_step
        if self.family == 'button-expert':
            return (self.require_button and self.button_reached and self.button_step is not None
                    and self.goal_step is not None and self.button_step <= self.goal_step)
        return False

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        if action not in CODES:
            raise ValueError('unknown Animal-AI action: ' + str(action))
        self._last_action = action
        obs, reward, terminated, truncated, info = self._w.step(np.asarray(CODES[action], dtype=np.int32))
        self.obs = obs
        self.steps += 1
        reward = float(reward)
        self.total_reward += reward
        self.native_terminated = bool(terminated)
        self.native_truncated = bool(truncated)
        self.native_done = bool(terminated or truncated)
        self._update_progress(reward)
        self.success_flag = bool(self._success_condition())
        objective_terminal = self.success_flag
        terminated_flag = bool(objective_terminal or self.native_terminated)
        truncated_flag = bool(not terminated_flag and (self.native_truncated or self.steps >= self.max_steps))
        self.terminated = terminated_flag
        self.truncated = truncated_flag
        if terminated_flag or truncated_flag:
            self.ended = True
        return Transition(reward, terminated_flag, truncated_flag)

    def frame(self):
        return self._camera

    def success(self):
        return bool(self.success_flag)

    def metrics(self):
        success = int(self.success())
        return {'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total_reward,
                'goal_collected': bool(self.goal_collected), 'bad_collected': bool(self.bad_collected),
                'goal_step': self.goal_step, 'bad_step': self.bad_step,
                'button_reached': bool(self.button_reached), 'button_step': self.button_step,
                'checkpoint_passed': bool(self.checkpoint_passed), 'checkpoint_step': self.checkpoint_step,
                'max_elevation': float(self.max_elevation), 'min_elevation': self.min_elevation,
                'goal_reward_threshold': self.goal_threshold, 'bad_reward_threshold': self.bad_threshold,
                'min_reward': float(self.min_reward), 'health': float(self.health),
                'native_done': bool(self.native_done),
                'native_terminated': bool(self.native_terminated),
                'native_truncated': bool(self.native_truncated)}

    def fingerprint(self):
        return state_hash(self._static_state())

    def close(self):
        try:
            self._w.close()
        except Exception:
            try:
                self._env.close()
            except Exception:
                pass

