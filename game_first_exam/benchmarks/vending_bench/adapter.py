"""Thin wrapper over the pinned Prosus 3.0.0 native economy."""
import copy
import hashlib
import inspect
import json
import math
import types
import typing
from pathlib import Path
import sys

from contracts import Capabilities, Transition

COMMIT = '08c5a42a24bedf40fbabee03748ac77ad0e600df'

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()

class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        root = Path(__file__).resolve().parent / 'vendor'
        manifest = json.loads((root / 'SOURCE.json').read_text())
        if instance['engine_commit'] != COMMIT or manifest['commit'] != COMMIT:
            raise ValueError('unsupported native Vending engine')
        for name, checksum in manifest['files'].items():
            if hashlib.sha256((root / name).read_bytes()).hexdigest() != checksum:
                raise ValueError('native source digest mismatch: ' + name)
        sys.path.insert(0, str(root))
        from vending import config
        from vending.engine import Engine
        if config.SIM_DAYS != 30 or config.STARTING_BALANCE != 1500:
            raise ValueError('unsupported native economy configuration')
        self.env = Engine.new(instance['seed'])
        self.tools = json.loads((root / 'tools.json').read_text())
        self.briefing = (root / 'briefing.txt').read_text()
        self.result = None

    def spec(self):
        return {'adapter_version': '1.0.0',
            'capabilities': Capabilities(images=False, action_mode='text').to_dict(),
            'action_schema': {'type': 'string', 'pattern': r'(?s)\{.*\}', 'max_length': 4096},
            'observation': 'Native briefing, tool descriptions and last native tool response; cached reads do not advance time.',
            'actions': 'JSON string {"tool": <one native business tool>, "arguments": <object>}. Every tool keeps its native time cost.',
            'goal': 'Finish all 30 simulated days and maximize the native final bank balance.'}

    def observe(self):
        return {'briefing': self.briefing, 'tools': copy.deepcopy(self.tools), 'last_response': self.result}

    def _parse(self, action):
        if not isinstance(action, str) or len(action) > 4096:
            raise ValueError('action must be a JSON string of at most 4096 characters')
        def finite(x):
            if isinstance(x, float) and not math.isfinite(x): raise ValueError('non-finite argument')
            if isinstance(x, dict):
                for v in x.values(): finite(v)
            if isinstance(x, list):
                for v in x: finite(v)
        value = json.loads(action)
        if not isinstance(value, dict) or set(value) != {'tool', 'arguments'}:
            raise ValueError('expected tool and arguments only')
        name, arguments = value['tool'], value['arguments']
        if not isinstance(name, str) or name not in self.tools or not isinstance(arguments, dict):
            raise ValueError('unknown native tool or invalid arguments')
        finite(arguments)
        method = getattr(self.env, 'tool_' + name)
        bound = inspect.signature(method).bind(**arguments)
        hints = typing.get_type_hints(method)
        def matches(value, kind):
            origin, args = typing.get_origin(kind), typing.get_args(kind)
            if origin in (typing.Union, types.UnionType): return any(matches(value, k) for k in args)
            if origin is dict:
                return isinstance(value, dict) and all(matches(k,args[0]) and matches(v,args[1]) for k,v in value.items())
            if kind is float: return type(value) in (int, float)
            if kind in (str, int, bool, type(None)): return type(value) is kind
            raise ValueError('unsupported native parameter annotation')
        for key, value in bound.arguments.items():
            if not matches(value, hints[key]): raise ValueError('invalid native parameter type: ' + key)
        return method, arguments

    def validate_action(self, action):
        self._parse(action)

    def step(self, action):
        if self.env.over: raise ValueError('episode closed')
        method, arguments = self._parse(action)
        self.result = method(**arguments)
        return Transition(0.0, terminated=bool(self.env.over))

    def success(self):
        return bool(self.env.score()['completed'])

    def metrics(self):
        score = self.env.score()
        return {'success': int(score['completed']), 'native_return': 0.0,
            'bank_score': score['reward'], 'final_balance': score['final_balance'],
            'finished': bool(score['finished']), 'bankrupt': bool(score['terminated']),
            'native_steps': score['tool_calls'], 'days_operated': score['days_operated'],
            'units_sold': score['units_sold'], 'sim_days': score['sim_days']}

    def fingerprint(self):
        return digest({'state': self.env.s, 'rng': self.env.rng.getstate()})

    def frame(self):
        # Text-native engine has no native visual renderer. No fabricated video.
        return None

    def close(self):
        pass
