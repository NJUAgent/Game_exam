"""Thin YGOEnv adapter: Yu-Gi-Oh! (ygopro) through the ygoenv envpool environment.

Upstream: sbl1996/ygo-agent at the pinned commit (unmodified ygoenv package).
The adapter calls `ygoenv.ygopro.init_module` with the pinned card database,
code list and deck directory (as ygoai's init_ygopro does) and wraps
`ygoenv.make(task_id='YGOPro-v1', env_type='gymnasium', ...)`.
`play_mode` freezes the opponent seat inside the native engine: `random` for
the Blue-Eyes exam, `bot` (the native GreedyAI) for the mirror match. For the
RL-challenge exam (`play_mode='self'`, `opponent='pretrained'`) the opponent
seat is driven by the upstream pretrained ygoai agent (release v0.1
`0546_22750M.flax_model`, RNNAgent in JAX/Flax) and the agent controls seat 0
through the public client. The observation is the native observation
dictionary (arrays serialized to JSON) plus the legal option indices. A win is
the native duel result; in self-play the final reward is relative to the last
acting seat (ygoenv's documented convention). The pinned initial_state_sha256
is a real calibrated digest of the frozen start state from the pinned build; a
different build fails closed until recalibrated.
"""
import importlib.metadata
import os
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from contracts import Capabilities, Transition
from encoding import state_hash

ENGINE_COMMIT = 'dbf5142d49aab2e6beb4150788d4fffec39ae3e5'
OBS_KEYS = ('cards_', 'global_', 'actions_', 'h_actions_', 'mask_')


def _jsonable(value):
    if isinstance(value, np.ndarray):
        if value.ndim and value.shape[0] == 1:
            return value[0].tolist()
        return value.tolist()
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, np.generic):
        return value.item()
    return value


def _idx(value):
    if isinstance(value, np.ndarray):
        return value[0] if value.ndim else value
    if isinstance(value, (list, tuple)):
        return value[0] if value else value
    return value


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for name, version in instance['engine_versions'].items():
            if importlib.metadata.version(name) != version:
                raise ValueError('ygoenv dependency version mismatch: ' + name)
        directory = os.environ.get('YGO_DIR', '/srv/ygo-agent')
        commit_file = Path(os.environ.get('YGO_COMMIT_FILE', '/srv/ygo_commit.txt'))
        if not commit_file.is_file() or commit_file.read_text().strip() != instance['engine_commit']:
            raise ValueError('ygoenv source commit pin mismatch; start with the pinned simulator source')
        self.opponent = instance['opponent']
        self.play_mode = instance['play_mode']
        self._model = None
        import ygoenv
        from ygoenv.ygopro import init_module

        root = Path(directory)
        db_path = root / 'assets/locale/en/cards.cdb'
        code_list = root / 'scripts/code_list.txt'
        decks = {p.stem: str(p) for p in (root / 'assets/deck').glob('*.ydk')}
        for name in (instance['deck1'], instance['deck2']):
            if name not in decks:
                raise ValueError('unknown YGOEnv deck: ' + str(name))
        init_module(str(db_path), str(code_list), decks)
        self.env = ygoenv.make(
            task_id=instance['native_env_id'], env_type='gymnasium', num_envs=1, num_threads=1,
            seed=int(instance['seed']), deck1=instance['deck1'], deck2=instance['deck2'],
            player=0, max_options=int(instance['max_options']),
            n_history_actions=int(instance['n_history_actions']),
            play_mode=self.play_mode, async_reset=False, verbose=False, record=False)
        obs, info = self.env.reset()
        self.obs = obs
        self.info = info
        self.steps = 0
        self.max_steps = instance['native_max_steps']
        self.ended = False
        self.native_done = False
        self.total_reward = 0.0
        self.winner = None
        self.final_reward = None
        self.win_reason = None
        self._recent = []
        self._last_action = None
        if self.opponent == 'pretrained':
            checkpoint = instance.get('opponent_checkpoint')
            if not checkpoint or not Path(checkpoint).is_file():
                raise ValueError('YGOEnv pretrained opponent checkpoint missing: ' + str(checkpoint))
            if self.play_mode != 'self':
                raise ValueError('YGOEnv pretrained opponent requires play_mode self')
            self._load_pretrained(Path(checkpoint), root)
            if self._to_play() != 0:
                self._advance_opponent()
        elif self.play_mode == 'self':
            raise ValueError('YGOEnv self play requires the pretrained opponent')

    def _load_pretrained(self, checkpoint, root):
        import jax
        import jax.numpy as jnp
        import flax

        if str(root) not in sys.path:
            sys.path.append(str(root))
        from ygoai.rl.jax.agent import RNNAgent, ModelArgs

        agent = RNNAgent(**asdict(ModelArgs()), embedding_shape=None)
        key = jax.random.PRNGKey(int(self.instance['seed']))
        sample_obs = jax.tree.map(lambda x: jnp.array([x]), self.env.observation_space.sample())
        rstate = agent.init_rnn_state(1)
        params = jax.jit(agent.init)(key, sample_obs, rstate)
        params = flax.serialization.from_bytes(params, checkpoint.read_bytes())
        params = jax.device_put(params)

        @jax.jit
        def step_fn(params, rstate, obs):
            next_rstate, logits, value = agent.apply(params, obs, rstate)[:3]
            return next_rstate, jax.nn.softmax(logits, axis=-1)

        self._model = (jnp, step_fn, params, rstate)

    def _model_action(self):
        if self._model is None:
            raise ValueError('no opponent policy loaded')
        jnp, step_fn, params, rstate = self._model
        obs = {k: jnp.asarray(np.asarray(v)) for k, v in self.obs.items() if k in OBS_KEYS}
        rstate, probs = step_fn(params, rstate, obs)
        self._model = (jnp, step_fn, params, rstate)
        return int(np.argmax(np.asarray(probs)[0]))

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=False, action_mode='text', native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'max_length': 4},
                'observation': 'Native ygoenv observation dictionary (cards_/global_/actions_/h_actions_/mask_) as JSON plus the legal option indices.'}

    def _to_play(self):
        return int(_idx(self.info.get('to_play', 0)))

    def _num_options(self):
        return int(_idx(self.info['num_options']))

    def observe(self):
        return {'observation': {k: _jsonable(self.obs[k]) for k in OBS_KEYS if k in self.obs},
                'legal_actions': list(range(self._num_options())),
                'to_play': self._to_play(),
                'agent_seat': 0,
                'steps_left': max(0, self.max_steps - self.steps)}

    def _env_step(self, action):
        acting = self._to_play()
        n_before = self._num_options()
        res = self.env.step(np.asarray([int(action)], dtype=np.int32))
        if len(res) == 5:
            obs, rewards, terminated, truncated, info = res
            done = bool(_idx(terminated)) or bool(_idx(truncated))
        else:
            obs, rewards, done, info = res
            done = bool(_idx(done))
        self.obs, self.info = obs, info
        reward = float(_idx(rewards))
        self.total_reward += reward
        self._recent.append({'step': self.steps, 'seat': acting, 'action': int(action), 'options': n_before, 'reward': reward})
        self._recent = self._recent[-8:]
        if done:
            self.native_done = True
            self.final_reward = self.total_reward
            if self.play_mode == 'self':
                # ygoenv: in self play the final reward is relative to the last acting seat
                self.winner = acting if self.final_reward > 0 else 1 - acting
            else:
                self.winner = 0 if self.final_reward > 0 else 1
            if 'win_reason' in self.info:
                self.win_reason = int(_idx(self.info['win_reason']))
            self.ended = True
        return reward

    def _advance_opponent(self):
        guard = 0
        while not self.ended and self._to_play() != 0:
            guard += 1
            if guard > 10000:
                raise RuntimeError('YGOEnv opponent did not yield the turn')
            self._env_step(self._model_action())

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        try:
            index = int(action)
        except (TypeError, ValueError):
            raise ValueError('action must be a legal option index')
        if not 0 <= index < self._num_options():
            raise ValueError('action outside the legal options')
        self._last_action = action
        if self._to_play() != 0:
            self._advance_opponent()
        reward = self._env_step(index)
        self.steps += 1
        if not self.ended and self.play_mode == 'self':
            self._advance_opponent()
        truncated = False
        if not self.ended and self.steps >= self.max_steps:
            self.ended = True
            truncated = True
        if not self.ended:
            truncated = False
        return Transition(reward, bool(self.native_done), bool(truncated))


    def frame(self):
        """Live audit-video frame: authored structured-state visualisation (no game pixels)."""
        W, H = 640, 360
        img = Image.new('RGB', (W, H), (16, 18, 30))
        dr = ImageDraw.Draw(img)
        def f(sz):
            try:
                return ImageFont.load_default(size=sz)
            except Exception:
                return ImageFont.load_default()
        f13, f11, f18 = f(13), f(11), f(18)
        dr.text((12, 10), 'YGOEnv ' + str(self.instance.get('env_id', '')) + ' - live audit visualisation (structured state, not native game pixels)', font=f13, fill=(255, 235, 150))
        dr.text((12, 32), 'pinned ygoenv; seat 0 = agent; opponent = %s (play_mode %s)' % (self.opponent, self.play_mode), font=f11, fill=(190, 200, 230))
        dr.rectangle([16, 58, 220, 180], fill=(26, 30, 56), outline=(110, 120, 190))
        dr.text((26, 64), 'You (seat 0)', font=f18, fill=(190, 205, 255))
        dr.text((26, 100), 'decisions: %d' % self.steps, font=f13, fill=(220, 225, 240))
        dr.text((26, 126), 'to_play: %d  options: %d' % (self._to_play(), self._num_options()), font=f11, fill=(200, 210, 235))
        dr.rectangle([W - 220, 58, W - 16, 180], fill=(56, 34, 26), outline=(200, 150, 110))
        dr.text((W - 210, 64), 'Opponent', font=f18, fill=(255, 215, 180))
        dr.text((W - 210, 100), str(self.opponent), font=f13, fill=(235, 215, 195))
        dr.text((232, 62), 'decision %d: legal options = %d (last agent action: %s)' % (self.steps, self._num_options(), getattr(self, '_last_action', None)), font=f13, fill=(230, 230, 240))
        dr.rectangle([16, 200, W - 16, 330], fill=(22, 24, 40), outline=(90, 100, 150))
        dr.text((26, 208), 'Last decisions (seat / action / legal options / reward):', font=f11, fill=(170, 185, 220))
        for i, rec in enumerate(self._recent[-6:]):
            dr.text((26, 230 + i * 16), 'step %d  seat %s  action %s of %s  reward %.3f' % (rec['step'], rec['seat'], rec['action'], rec['options'], rec['reward']), font=f11, fill=(220, 225, 240))
        if self.ended:
            win = self.success()
            dr.rectangle([W - 260, 120, W - 30, 176], fill=(18, 60, 30) if win else (90, 30, 30), outline=(255, 220, 120), width=3)
            dr.text((W - 248, 132), 'RESULT: ' + ('WIN' if win else 'LOSS'), font=f18, fill=(255, 240, 170))
        dr.rectangle([0, H - 20, W, H], fill=(18, 18, 22))
        dr.text((8, H - 18), 'live audit video - authored structured-state visualisation; recording never decides the grade', font=f11, fill=(190, 190, 200))
        return np.asarray(img, dtype=np.uint8)

    def success(self):
        return bool(self.native_done and self.winner == 0)

    def metrics(self):
        success = int(self.success())
        return {'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total_reward,
                'final_reward': self.final_reward, 'winner': self.winner,
                'win_reason': self.win_reason, 'native_done': self.native_done}

    def fingerprint(self):
        obs = self.obs
        summary = {}
        if isinstance(obs, dict):
            for k in OBS_KEYS:
                if k in obs:
                    summary[k] = int(np.asarray(obs[k]).sum())
        return state_hash({'adapter': 'ygoenv', 'family': self.instance['family'],
                           'steps': self.steps, 'to_play': self._to_play(),
                           'num_options': self._num_options(),
                           'obs': summary, 'terminated': self.native_done,
                           'winner': self.winner})

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
