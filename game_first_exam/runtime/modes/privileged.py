"""Local native environment access. Only saved actions cross the verifier boundary."""
import json
from pathlib import Path
from config_schema import validate_instance
from mode_config import ACTION_SCHEMA, validate_actions


class Session:
    def __init__(self, instance='/app/instance.json', assets='/app/assets'):
        from adapter import Adapter
        self.factory = Adapter
        self.instance = validate_instance(json.loads(Path(instance).read_text()))
        self.assets = Path(assets)
        self.adapter = None
        self._resets = 0
        self.reset()

    @property
    def env(self):
        """The actual local Gymnasium environment; privileged code may inspect it."""
        return self.adapter.env

    def reset(self):
        self.close()
        self.adapter = self.factory(self.instance, self.assets)
        if self.adapter.fingerprint() != self.instance['initial_state_sha256']:
            self.close()
            raise ValueError('frozen initial state mismatch')
        self.actions = []
        self.done = False
        self._resets += 1
        return self.observe()

    def spec(self):
        # The local privileged view is wider than the standard adapter's filtered view.
        fields = list(self.adapter.obs)
        return {**self.adapter.spec(), 'execution_mode': 'privileged', 'protocol': ACTION_SCHEMA,
                'observation_profile': 'native-full-observation-v1',
                'observation_fields': fields, 'local_reset': True,
                'observation': 'Complete native arrays serialized as JSON lists. Fields are '
                               + ', '.join(fields) + '.'}

    def observe(self):
        observation = {k: v.tolist() if hasattr(v, 'tolist') else v for k, v in self.adapter.obs.items()}
        return {'step': len(self.actions), 'done': self.done, 'observation': observation}

    def step(self, action):
        if self.done or not isinstance(action, str) or action not in self.spec()['action_schema']['enum']:
            raise ValueError('closed episode or invalid action')
        transition = self.adapter.step(action)
        self.actions.append(action)
        self.done = transition.terminated or transition.truncated
        return self.observe()

    def status(self):
        """Local EFE-style diagnostics for this rollout. The initial reset counts."""
        return {'success': bool(self.adapter.success()), 'sim_steps': len(self.actions),
                'resets': self._resets, 'state_sha': self.adapter.fingerprint()}

    def _validate(self, actions):
        # Preflight binds the verifier's max_actions to this same native limit.
        return validate_actions(actions, self.spec()['action_schema']['enum'], self.instance['native_max_steps'])

    def replay(self, actions):
        """Rebuild the frozen instance and try a candidate without writing a submission."""
        candidate = self._validate(actions).copy()
        self.reset()
        for action in candidate:
            if self.done:
                # Do not leave a winning prefix as the current, saveable trajectory.
                self.reset()
                raise ValueError('actions after episode end')
            self.step(action)
        return self.status()

    def save(self, path='/app/output/actions.json'):
        actions = self._validate(self.actions)
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({'schema': ACTION_SCHEMA, 'actions': actions}) + '\n')

    def close(self):
        if self.adapter is not None:
            self.adapter.close()
            self.adapter = None
