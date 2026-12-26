"""Game Exam IPC adapter for a single upstream billiards exam shot."""
import copy
import hashlib
import json
import math
import os
import subprocess
import time

from contracts import Transition
from instance_schema import CAPABILITIES, COMMIT
from metric_rules import score


def whole_range(maximum, width):
    """Pattern for zero-padded integers no greater than maximum."""
    bound = str(maximum).zfill(width)
    branches = []
    for i, digit in enumerate(bound):
        if digit != '0':
            head = f'[0-{int(digit) - 1}]' if digit != '1' else '0'
            tail = f'[0-9]{{{width - i - 1}}}' if i < width - 1 else ''
            branches.append(bound[:i] + head + tail)
    return '(?:' + '|'.join([*branches, bound]) + ')'


PATTERN = ' '.join((
    'shoot', whole_range(6_283_185, 8), '(?!0000000)' + whole_range(5_240_000, 7),
    '[+-]' + whole_range(450_001, 6), '[+-]' + whole_range(450_001, 6),
    whole_range(1_256_637, 7),
))


class Adapter:
    def __init__(self, instance, assets=None):
        self.layout = instance['layout']
        self.output = None
        if os.environ.get('BILLIARDS_RECORD'):
            from pathlib import Path
            self.output = Path(os.environ['BILLIARDS_RECORD'])
        self.shot = None
        self.shot_utc = None
        self.engine = subprocess.Popen(
            [os.environ.get('BILLIARDS_NODE', '/usr/local/bin/node'),
             os.environ.get('BILLIARDS_ENGINE', '/opt/billiards/engine.mjs')],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
        )
        try:
            self.initial = self._ask({'action': 'init', 'layout': self.layout})
            if self.initial['commit'] != COMMIT:
                raise ValueError('unexpected native engine identity')
            if self.output is not None:
                # Retain the original rack when an episode ends without a stroke.
                self.record([self.initial['balls']] * 6)
        except BaseException:
            self.close()
            raise

    def _ask(self, request):
        self.engine.stdin.write(json.dumps(request, allow_nan=False) + '\n')
        self.engine.stdin.flush()
        raw = self.engine.stdout.readline()
        if not raw:
            raise RuntimeError('native engine exited')
        result = json.loads(raw)
        if 'error' in result:
            raise RuntimeError(result['error'])
        return result

    def spec(self):
        return {'adapter_version': '1.0.0', 'capabilities': CAPABILITIES,
                'action_schema': {'type': 'string', 'pattern': PATTERN, 'max_length': 48},
                'geometry': copy.deepcopy(self.initial['geometry'])}

    def observe(self):
        return {'balls': copy.deepcopy(self.shot['balls'] if self.shot else self.initial['balls']),
                'cue_ball': self.layout['cue_ball'], 'target_zones': copy.deepcopy(self.layout['zones']),
                'paper': self.layout['paper'], 'safety_task': self.layout['no_pot'],
                'score': score(self.layout, self.shot) if self.shot else None}

    def step(self, action):
        # Validate the individual fields before accounting. The combined spin
        # vector is projected onto the native circular cue contact limit.
        shot = [int(v) / 1_000_000 for v in action.split()[1:]]
        radius = math.hypot(shot[2], shot[3])
        if radius > 0.450001:
            shot[2] *= 0.45 / radius
            shot[3] *= 0.45 / radius
        self.shot_utc = time.time()
        result = self._ask({'action': 'shoot', 'shot': shot})
        frames = result.pop('frames')
        if self.output is not None:
            self.record(frames, result['ticks'])
        self.shot = result
        return Transition(score(self.layout, self.shot)['exam_fraction'], terminated=True)

    def metrics(self):
        return {**score(self.layout, self.shot), 'shot': self.shot, 'shot_utc': self.shot_utc}

    def success(self):
        return score(self.layout, self.shot)['full_points']

    def fingerprint(self):
        data = {'initial': self.initial, 'shot': self.shot}
        return hashlib.sha256(json.dumps(data, sort_keys=True, separators=(',', ':'),
                                         allow_nan=False).encode()).hexdigest()

    def frame(self):
        # Render on our sampled native ticks, separately from the common two-step recorder.
        return None

    def record(self, frames, ticks=0):
        import imageio.v2 as imageio
        import numpy as np
        from PIL import Image, ImageDraw

        self.output.mkdir(parents=True, exist_ok=True)
        g = self.initial['geometry']
        size = (720, 390)
        scale = min(670 / (2 * g['x_limit']), 350 / (2 * g['y_limit']))
        palette = ('white', '#ffc107', '#209447', '#8c522e', '#2777d6', '#e88bae', '#222222')

        def point(x, y):
            return (size[0] / 2 + x * scale, size[1] / 2 - y * scale)

        # One public step spans many native frames. Keep its recording status
        # separate from the framework recorder, which only sees public steps.
        status = {'ticks': ticks, 'frames': 0, 'fps': 6, 'render_error': None}
        try:
            with imageio.get_writer(self.output / 'replay.mp4', fps=6, codec='libx264',
                                    macro_block_size=1) as writer:
                for balls in frames:
                    canvas = Image.new('RGB', size, '#14301f')
                    painter = ImageDraw.Draw(canvas)
                    painter.rectangle([point(-g['x_limit'], g['y_limit']),
                                       point(g['x_limit'], -g['y_limit'])], fill='#21664a', outline='#a88e60')
                    for zone in self.layout['zones']:
                        x, y = point(zone['x'], zone['y'])
                        rx, ry = scale * zone['rx'], scale * zone['ry']
                        painter.ellipse((x-rx, y-ry, x+rx, y+ry), outline='#d2c779')
                    for px, py in g['pockets']:
                        x, y = point(px, py)
                        painter.ellipse((x-6, y-6, x+6, y+6), fill='#111111')
                    for b in balls:
                        if not b['on_table']:
                            continue
                        x, y = point(b['x'], b['y'])
                        r = g['ball_radius'] * scale
                        color = palette[b['id']] if b['id'] < len(palette) else '#c5363e'
                        if self.layout['paper'] != 'snooker' and b['id'] >= 2:
                            color = '#c5363e'
                        painter.ellipse((x-r, y-r, x+r, y+r), fill=color)
                    writer.append_data(np.asarray(canvas))
                canvas.save(self.output / 'replay.last.png')
            status['frames'] = len(frames)
        except Exception as exc:
            status['render_error'] = f'{type(exc).__name__}: {exc}'
            for name in ('replay.mp4', 'replay.last.png'):
                (self.output / name).unlink(missing_ok=True)
        (self.output / 'billiards-replay.json').write_text(json.dumps(status) + '\n')

    def close(self):
        self.engine.stdin.close()
        try:
            self.engine.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.engine.kill()
            self.engine.wait()
        finally:
            self.engine.stdout.close()
