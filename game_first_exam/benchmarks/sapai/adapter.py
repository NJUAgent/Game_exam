"""Thin SAPAI Gym adapter: Super Auto Pets through the sapai-gym environment.

Upstream: alexdriedger/sapai-gym at the pinned commit plus manny405/sapai
(unmodified). The adapter wraps SuperAutoPetsEnv with a frozen, seeded
opponent generator and exposes the live player/shop state as JSON plus the
legal action indices; actions are a legal integer action index.
The live audit frame draws both the agent's own team and the upcoming opponent
team from the simulator's generated opponent list; the opponent team is display-only
and is never part of the agent observation.
The calibrated fingerprint binds the public native shop, team and legal actions.
"""
import importlib.metadata
import os
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from contracts import Capabilities, Transition
from encoding import state_hash

SAPAI_COMMIT = 'e4c2496ded1f4f79cba1de9d10f2e7aaea11829a'
SAPAI_GYM_COMMIT = '8d7e317e3bdced94ac95f169895a9b0f9bb18494'
FAMILY_TARGETS = {'team-building': 1, 'arena-5wins': 5, 'arena-10wins': 10}


def _scalar(value):
    if isinstance(value, np.ndarray):
        return value.item() if value.ndim == 0 or value.size == 1 else value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    return value



# ---- authored board display (state visualisation, not game pixels) ----
FONT_CANDIDATES = [
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
]

BG = (247, 241, 227)
CARD = (255, 255, 255)
DARK = (45, 62, 70)
TEAL = (46, 107, 102)
CREAM = (255, 246, 224)
GOLD = (250, 190, 40)
ORANGE = (240, 120, 40)
RED = (230, 80, 90)
GREEN = (110, 170, 90)
GREY = (160, 160, 165)


def font(size):
    for path in FONT_CANDIDATES:
        if path and os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    try:
        return ImageFont.load_default(size=size)
    except Exception:
        return ImageFont.load_default()


def txt(dr, xy, s, size=16, fill=DARK, anchor=None):
    dr.text(xy, str(s), font=font(size), fill=fill, anchor=anchor)


KINDS = {
    'ant': ('ant', (150, 100, 60)), 'cricket': ('bug', (110, 170, 80)),
    'mosquito': ('bug', (120, 90, 150)), 'spider': ('bug', (70, 70, 90)),
    'fly': ('bug', (110, 110, 120)), 'beetle': ('bug', (80, 120, 70)),
    'duck': ('bird', (250, 210, 60)), 'chick': ('bird', (250, 220, 90)),
    'pigeon': ('bird', (150, 160, 180)), 'swan': ('bird', (250, 250, 250)),
    'owl': ('owl', (160, 120, 80)), 'fish': ('fish', (90, 160, 220)),
    'shrimp': ('fish', (240, 140, 110)), 'dolphin': ('fish', (110, 170, 230)),
    'whale': ('fish', (100, 140, 210)), 'pig': ('pig', (245, 175, 185)),
    'boar': ('pig', (170, 120, 90)), 'beaver': ('beaver', (150, 100, 60)),
    'horse': ('horse', (170, 120, 80)), 'pony': ('horse', (210, 170, 130)),
    'crab': ('crab', (230, 100, 90)), 'seal': ('seal', (150, 160, 170)),
    'otter': ('otter', (150, 110, 80)), 'sloth': ('sloth', (170, 150, 120)),
    'rabbit': ('bunny', (240, 235, 230)), 'bunny': ('bunny', (240, 235, 230)),
    'dog': ('dog', (200, 150, 100)), 'puppy': ('dog', (210, 170, 120)),
    'cat': ('cat', (240, 160, 80)), 'kitten': ('cat', (245, 180, 110)),
    'monkey': ('monkey', (160, 110, 70)), 'bear': ('bear', (140, 95, 60)),
    'panda': ('panda', (240, 240, 240)), 'tiger': ('cat', (230, 140, 60)),
    'lion': ('cat', (220, 170, 80)), 'turtle': ('turtle', (120, 160, 90)),
    'snail': ('snail', (170, 140, 110)), 'camel': ('camel', (210, 170, 110)),
    'giraffe': ('giraffe', (240, 190, 100)), 'elephant': ('elephant', (150, 150, 160)),
    'hippo': ('hippo', (170, 140, 150)), 'crocodile': ('lizard', (110, 160, 90)),
    'dragon': ('lizard', (200, 90, 80)), 'dodo': ('bird', (200, 160, 120)),
    'mammoth': ('elephant', (150, 120, 90)), 'skunk': ('skunk', (90, 90, 100)),
    'hedgehog': ('hedgehog', (150, 110, 80)), 'squirrel': ('squirrel', (180, 120, 70)),
}


def pet_kind(name):
    s = str(name or '').lower().replace('pet-', '').replace('_', '-')
    for key, val in KINDS.items():
        if key in s:
            return val
    return ('paw', (170, 150, 120)) if name else (None, None)


def pet_short(name):
    return str(name or '').replace('pet-', '').replace('-', ' ').replace('_', ' ').strip().title()


def draw_pet(dr, cx, cy, r, name):
    kind, colour = pet_kind(name)
    if kind is None:
        dr.rounded_rectangle([cx - r, cy - r, cx + r, cy + r], radius=r // 3, outline=(200, 195, 185), width=2)
        txt(dr, (cx, cy), '?', size=int(r * 0.9), fill=(200, 195, 185), anchor='mm')
        return
    # ears / extras behind head
    if kind in ('cat', 'dog', 'bug', 'panda', 'bear', 'bunny', 'horse', 'pig', 'crab'):
        if kind == 'bunny':
            dr.ellipse([cx - r * 0.7, cy - r * 1.5, cx - r * 0.15, cy - r * 0.4], fill=colour, outline=DARK, width=2)
            dr.ellipse([cx + r * 0.15, cy - r * 1.5, cx + r * 0.7, cy - r * 0.4], fill=colour, outline=DARK, width=2)
        elif kind in ('cat', 'dog', 'panda', 'bear'):
            for sx in (-1, 1):
                dr.polygon([(cx + sx * r * 0.85, cy - r * 0.55), (cx + sx * r * 0.5, cy - r * 1.25),
                            (cx + sx * r * 0.15, cy - r * 0.8)], fill=colour, outline=DARK)
        elif kind == 'horse':
            dr.polygon([(cx - r * 0.15, cy - r * 1.1), (cx + r * 0.15, cy - r * 1.1), (cx, cy - r * 0.5)], fill=colour, outline=DARK)
    head = [cx - r, cy - r, cx + r, cy + r]
    dr.ellipse(head, fill=colour, outline=DARK, width=2)
    eye = max(2, int(r * 0.12))
    for sx in (-1, 1):
        dr.ellipse([cx + sx * r * 0.38 - eye, cy - r * 0.22 - eye, cx + sx * r * 0.38 + eye, cy - r * 0.22 + eye], fill=DARK)
    # face details
    if kind == 'bird':
        dr.polygon([(cx - r * 0.25, cy + r * 0.1), (cx + r * 0.25, cy + r * 0.1), (cx, cy + r * 0.55)], fill=ORANGE, outline=DARK)
    elif kind == 'pig':
        dr.ellipse([cx - r * 0.35, cy + r * 0.12, cx + r * 0.35, cy + r * 0.6], fill=(240, 140, 155), outline=DARK, width=2)
        dr.ellipse([cx - r * 0.12, cy + r * 0.3, cx - r * 0.04, cy + r * 0.4], fill=DARK)
        dr.ellipse([cx + r * 0.04, cy + r * 0.3, cx + r * 0.12, cy + r * 0.4], fill=DARK)
    elif kind == 'fish':
        dr.polygon([(cx - r * 1.25, cy), (cx - r * 0.8, cy - r * 0.5), (cx - r * 0.8, cy + r * 0.5)], fill=colour, outline=DARK)
        dr.arc([cx - r * 0.2, cy + r * 0.1, cx + r * 0.5, cy + r * 0.7], 200, 340, fill=DARK, width=2)
    elif kind == 'crab':
        for sx in (-1, 1):
            dr.ellipse([cx + sx * r * 0.95 - r * 0.35, cy + r * 0.1, cx + sx * r * 0.95 + r * 0.35, cy + r * 0.8], fill=ORANGE, outline=DARK, width=2)
        dr.arc([cx - r * 0.3, cy + r * 0.15, cx + r * 0.3, cy + r * 0.65], 10, 170, fill=DARK, width=2)
    elif kind == 'bug':
        dr.line([(cx - r * 0.3, cy - r * 0.9), (cx - r * 0.55, cy - r * 1.5)], fill=DARK, width=2)
        dr.line([(cx + r * 0.3, cy - r * 0.9), (cx + r * 0.55, cy - r * 1.5)], fill=DARK, width=2)
        dr.arc([cx - r * 0.3, cy + r * 0.15, cx + r * 0.3, cy + r * 0.65], 10, 170, fill=DARK, width=2)
    elif kind == 'panda':
        for sx in (-1, 1):
            dr.ellipse([cx + sx * r * 0.38 - r * 0.28, cy - r * 0.22 - r * 0.22, cx + sx * r * 0.38 + r * 0.28, cy - r * 0.22 + r * 0.22], fill=DARK)
        dr.ellipse([cx - r * 0.18, cy + r * 0.25, cx + r * 0.18, cy + r * 0.5], fill=DARK)
    elif kind == 'owl':
        for sx in (-1, 1):
            dr.ellipse([cx + sx * r * 0.38 - r * 0.3, cy - r * 0.35, cx + sx * r * 0.38 + r * 0.3, cy - r * 0.05], fill=(250, 245, 230), outline=DARK, width=1)
        dr.polygon([(cx - r * 0.15, cy + r * 0.1), (cx + r * 0.15, cy + r * 0.1), (cx, cy + r * 0.45)], fill=ORANGE, outline=DARK)
    elif kind in ('seal', 'otter', 'sloth', 'monkey', 'horse', 'camel', 'giraffe', 'elephant', 'hippo', 'snail', 'turtle', 'lizard', 'skunk', 'hedgehog', 'squirrel', 'beaver', 'hippo', 'paw'):
        dr.ellipse([cx - r * 0.22, cy + r * 0.18, cx + r * 0.22, cy + r * 0.52], fill=(250, 240, 225), outline=DARK, width=1)
        dr.ellipse([cx - r * 0.08, cy + r * 0.25, cx + r * 0.08, cy + r * 0.38], fill=DARK)
    else:
        dr.arc([cx - r * 0.3, cy + r * 0.1, cx + r * 0.3, cy + r * 0.65], 10, 170, fill=DARK, width=2)


def heart(dr, x, y, s, fill=RED):
    dr.ellipse([x, y, x + s * 0.55, y + s * 0.55], fill=fill, outline=DARK)
    dr.ellipse([x + s * 0.45, y, x + s, y + s * 0.55], fill=fill, outline=DARK)
    dr.polygon([(x + s * 0.02, y + s * 0.38), (x + s * 0.98, y + s * 0.38), (x + s * 0.5, y + s)], fill=fill, outline=DARK)


def coin(dr, cx, cy, r, fill=GOLD):
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill, outline=(170, 120, 20), width=2)
    dr.ellipse([cx - r * 0.55, cy - r * 0.55, cx + r * 0.55, cy + r * 0.55], outline=(190, 140, 30), width=2)


def sword(dr, cx, cy, r):
    dr.polygon([(cx, cy - r), (cx + r * 0.45, cy - r * 0.2), (cx + r * 0.2, cy - r * 0.1),
                (cx + r * 0.2, cy + r * 0.7), (cx - r * 0.2, cy + r * 0.7), (cx - r * 0.2, cy - r * 0.1),
                (cx - r * 0.45, cy - r * 0.2)], fill=(255, 235, 200), outline=DARK)


def _team_panel(dr, title, team, y0, outline=(215, 205, 185), title_color=(110, 95, 70)):
    dr.rounded_rectangle([20, y0, 780, y0 + 220], radius=16, fill=CREAM, outline=(220, 205, 175), width=2)
    txt(dr, (34, y0 + 8), title, 16, title_color)
    team = team or []
    for i in range(5):
        cx0 = 34 + i * 148
        top = y0 + 32
        dr.rounded_rectangle([cx0, top, cx0 + 136, top + 180], radius=14, fill=CARD, outline=outline, width=2)
        x = cx0 + 68
        txt(dr, (cx0 + 8, top + 6), f"#{i + 1}", 11, (190, 180, 160))
        pet = team[i] if i < len(team) else None
        if pet:
            name = pet.get('name') if isinstance(pet, dict) else str(pet)
            draw_pet(dr, x, top + 52, 30, name)
            txt(dr, (x, top + 96), pet_short(name)[:11], 15, DARK, anchor='mm')
            atk = pet.get('attack') if isinstance(pet, dict) else None
            hp = pet.get('health') if isinstance(pet, dict) else None
            if atk is not None:
                dr.rounded_rectangle([cx0 + 10, top + 116, cx0 + 60, top + 150], radius=10, fill=(255, 236, 210), outline=ORANGE, width=2)
                sword(dr, cx0 + 26, top + 133, 11)
                txt(dr, (cx0 + 40, top + 132), f"{int(atk)}", 17, (170, 80, 20), anchor='lm')
            if hp is not None:
                dr.rounded_rectangle([cx0 + 74, top + 116, cx0 + 126, top + 150], radius=10, fill=(255, 226, 228), outline=RED, width=2)
                heart(dr, cx0 + 82, top + 124, 20)
                txt(dr, (cx0 + 106, top + 132), f"{int(hp)}", 17, (160, 40, 50), anchor='lm')
            status = pet.get('status') if isinstance(pet, dict) else None
            if status in ('poison', 'weak', 'freeze', 'faint', 'stunned'):
                txt(dr, (x, top + 162), str(status).upper(), 11, (150, 90, 160), anchor='mm')
        else:
            txt(dr, (x, top + 82), 'empty', 15, (200, 192, 175), anchor='mm')


def render(view):
    W, H = 800, 720
    img = Image.new('RGB', (W, H), BG)
    dr = ImageDraw.Draw(img)
    # top bar
    dr.rectangle([0, 0, W, 62], fill=TEAL)
    dr.rectangle([0, 58, W, 62], fill=(30, 80, 76))
    txt(dr, (20, 10), 'SAPAI GYM', 24, (255, 255, 255))
    txt(dr, (20, 38), str(view.get('env_id', '')), 13, (220, 240, 235))
    # stats right side
    stats_x = 400
    coin(dr, stats_x, 31, 13)
    txt(dr, (stats_x + 20, 18), str(view.get('gold', 0)), 22, (255, 255, 255))
    heart(dr, stats_x + 76, 18, 26)
    txt(dr, (stats_x + 110, 18), str(view.get('lives', 0)), 22, (255, 255, 255))
    txt(dr, (stats_x + 166, 18), 'WINS', 12, (200, 235, 230))
    txt(dr, (stats_x + 166, 30), f"{view.get('wins', 0)}/{view.get('target_wins', 10)}", 20, (255, 255, 255))
    txt(dr, (W - 150, 12), f"TURN {view.get('turn', 0)}", 20, (255, 255, 255))
    txt(dr, (W - 150, 36), f"step {view.get('steps', 0)}", 12, (215, 235, 230))
    # both teams: display-only audit view (agent observation remains own state only)
    _team_panel(dr, 'YOUR TEAM', view.get('team'), 74)
    _team_panel(dr, f"ENEMY TEAM (TURN {view.get('turn', 0)})", view.get('opponent_team'), 302,
                outline=(230, 175, 170), title_color=(135, 60, 55))
    # shop panel
    shop = view.get('shop') or []
    sy = 530
    dr.rounded_rectangle([20, sy, W - 20, sy + 160], radius=16, fill=(238, 230, 212), outline=(220, 205, 175), width=2)
    txt(dr, (34, sy + 6), 'SHOP', 16, (110, 95, 70))
    if shop:
        for i, slot in enumerate(shop[:7]):
            sx = 34 + i * 106
            top = sy + 30
            dr.rounded_rectangle([sx, top, sx + 96, top + 100], radius=12, fill=CARD, outline=(210, 200, 180), width=2)
            st = str(slot.get('slot_type', ''))
            name = slot.get('name') or ('empty' if st == 'empty' else '')
            if name and st != 'empty':
                if 'pet' in st.lower():
                    draw_pet(dr, sx + 48, top + 26, 18, name)
                else:
                    dr.rounded_rectangle([sx + 30, top + 10, sx + 66, top + 42], radius=8, fill=GREEN if 'food' in st.lower() or 'item' in st.lower() else GREY, outline=DARK, width=2)
                    txt(dr, (sx + 48, top + 26), str(name).replace('-', ' ')[:4].upper(), 11, (255, 255, 255), anchor='mm')
                txt(dr, (sx + 48, top + 58), pet_short(name)[:10], 12, DARK, anchor='mm')
                cost = slot.get('cost')
                if cost is not None:
                    coin(dr, sx + 30, top + 82, 7)
                    txt(dr, (sx + 42, top + 74), str(int(cost)), 12, (140, 100, 20))
            else:
                txt(dr, (sx + 48, top + 42), 'sold', 12, (200, 192, 175), anchor='mm')
    else:
        txt(dr, (34, sy + 56), 'shop state is recorded in live trials (not stored in this archived demo trace)', 13, (150, 140, 120))
    # action / result line
    last = view.get('last_action')
    if last is not None:
        txt(dr, (W - 190, sy + 8), f"last action {last}", 13, (120, 105, 80))
    if view.get('ended'):
        win = bool(view.get('success'))
        col = (60, 160, 90) if win else (200, 70, 80)
        dr.rounded_rectangle([272, 10, 392, 52], radius=14, fill=col, outline=(255, 250, 240), width=3)
        txt(dr, (332, 31), 'WIN!' if win else 'LOSS', 28, (255, 255, 255), anchor='mm')
    # footer
    dr.rectangle([0, H - 22, W, H], fill=(35, 45, 50))
    txt(dr, (8, H - 19), view.get('caption', 'SAPAI Gym'), 11, (200, 215, 215))
    return img


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for name, version in instance['engine_versions'].items():
            if importlib.metadata.version(name) != version:
                raise ValueError('sapai dependency version mismatch: ' + name)
        directory = os.environ.get('SAPAI_DIR', '/srv/sapai')
        if directory not in sys.path:
            sys.path.insert(0, directory)
        commit_file = Path(os.environ.get('SAPAI_COMMIT_FILE', '/srv/sapai_commit.txt'))
        if not commit_file.is_file() or commit_file.read_text().strip() != SAPAI_COMMIT:
            raise ValueError('sapai source commit pin mismatch; start with the pinned simulator source')
        from sapai_gym import SuperAutoPetsEnv
        from sapai_gym.opponent_gen.opponent_generators import (
            biggest_numbers_horizontal_opp_generator, random_opp_generator)

        self._env_cls = SuperAutoPetsEnv
        self._generators = {'random': random_opp_generator,
                            'biggest_numbers_horizontal': biggest_numbers_horizontal_opp_generator}
        self.opponent = instance['opponent']
        self.seed = int(instance['opponent_seed'])
        self.target_wins = int(instance['target_wins'])
        self.max_losses = instance.get('max_losses')
        self.runs = int(instance.get('runs') or 1)
        self.runs_required = int(instance.get('runs_required') or 1)
        self.run_seeds = list(instance.get('run_seeds') or [self.seed] * self.runs)
        self.per_run_budget = int(instance['native_max_steps']) // self.runs
        self.max_steps = int(instance['native_max_steps'])
        self.steps = 0
        self.run_index = -1
        self.run_results = []
        self.run_steps = 0
        self.run_reward = 0.0
        self.total_reward = 0.0
        self._wins = 0
        self._lives = 0
        self._turn = 0
        self._losses = 0
        self._max_losses = self.max_losses
        self.ended = False
        self.native_done = False
        self.terminated = False
        self.truncated = False
        self._last_action = None
        self._start_run(0)

    def _start_run(self, index):
        self.run_index = index
        self.run_steps = 0
        self.run_reward = 0.0
        seed = int(self.run_seeds[index])
        random.seed(seed)
        np.random.seed(seed)
        generator = self._generators.get(self.opponent)
        if generator is None:
            raise ValueError('unsupported SAPAI opponent generator: ' + str(self.opponent))
        opponents = generator(25)
        self.env = self._env_cls(lambda num_turns: opponents, valid_actions_only=False)
        self._vector = self.env.reset()
        player = self.env.player
        self._wins = int(getattr(player, 'wins', 0))
        self._lives = int(getattr(player, 'lives', 0))
        self._turn = int(getattr(player, 'turn', 0))
        self._losses = 0
        self._prev_lives = self._lives

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=False, action_mode='text', native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'pattern': r'^[0-9]+$', 'max_length': 3},
                'observation': 'Live player/team/shop state as JSON plus the legal action indices and run progress.'}

    def _legal(self):
        return sorted(int(a) for a in self.env._avail_actions().keys())

    def _snapshot(self):
        player = self.env.player
        team = []
        for slot in getattr(player, 'team', []):
            pet = getattr(slot, 'pet', None)
            if pet is None or getattr(pet, 'name', 'pet-none') == 'pet-none':
                team.append(None)
            else:
                team.append({'name': getattr(pet, 'name', None),
                              'attack': float(getattr(pet, 'attack', 0)),
                              'health': float(getattr(pet, 'health', 0)),
                              'status': getattr(pet, 'status', None)})
        shop = []
        shop_obj = getattr(player, 'shop', None)
        for slot in getattr(shop_obj, 'shop_slots', []) or []:
            item = getattr(slot, 'item', None)
            shop.append({'slot_type': getattr(slot, 'slot_type', None),
                          'name': getattr(item, 'name', None),
                          'cost': getattr(slot, 'cost', None),
                          'attack': _scalar(getattr(item, 'attack', None)),
                          'health': _scalar(getattr(item, 'health', None)),
                          'status': getattr(item, 'status', None)})
        return {'gold': int(getattr(player, 'gold', 0)),
                'wins': int(getattr(player, 'wins', 0)),
                'lives': int(getattr(player, 'lives', 0)),
                'turn': int(getattr(player, 'turn', 0)),
                'losses': int(self._losses),
                'max_losses': self._max_losses,
                'team': team, 'shop': shop,
                'target_wins': self.target_wins,
                'steps_left': max(0, self.per_run_budget - self.run_steps)}

    def observe(self):
        return {'state': self._snapshot(), 'legal_actions': self._legal() if not self.ended else [],
                'native_observation': np.asarray(self._vector).tolist(),
                'run': self.run_index + 1, 'runs_total': self.runs,
                'runs_required_success': self.runs_required,
                'completed_runs': [{'won': r['won'], 'wins': r['wins'], 'lives': r['lives']}
                                   for r in self.run_results]}

    def is_legal_action(self, action):
        return not self.ended and int(action) in self._legal()

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        try:
            index = int(action)
        except (TypeError, ValueError):
            raise ValueError('action must be a legal integer action index')
        if index not in self._legal():
            raise ValueError('action is not a legal SAPAI action')
        self._last_action = action
        before = self.run_reward
        res = self.env.step(index)
        if len(res) == 5:
            obs, reward, terminated, truncated, info = res
            done = bool(_scalar(terminated)) or bool(_scalar(truncated))
        else:
            obs, reward, done, info = res
            done = bool(_scalar(done))
        self._vector = obs
        self.steps += 1
        self.run_steps += 1
        reward_value = float(_scalar(reward))
        self.run_reward += reward_value
        self.total_reward += reward_value
        player = self.env.player
        self._wins = int(getattr(player, 'wins', 0))
        self._lives = int(getattr(player, 'lives', 0))
        self._turn = int(getattr(player, 'turn', 0))
        if self._lives < self._prev_lives:
            self._losses += 1
        self._prev_lives = self._lives
        run_won = bool(self._wins >= self.target_wins and
                       (self._max_losses is None or self._losses <= int(self._max_losses)))
        over_losses = self._max_losses is not None and self._losses > int(self._max_losses)
        run_budget = self.run_steps >= self.per_run_budget
        # The reduced target and loss ceiling are exam rules. Preserve Gym's
        # own termination flag even when a target coincides with the budget.
        policy_stop = bool(not done and (run_won or over_losses))
        run_terminated = done
        run_truncated = bool(not done and not policy_stop and run_budget)
        if run_terminated or policy_stop or run_truncated:
            self.run_results.append({'won': int(run_won), 'wins': self._wins, 'lives': self._lives,
                                     'losses': self._losses, 'steps': self.run_steps,
                                     'terminated': int(run_terminated)})
            if self.run_index + 1 < self.runs:
                self.env.close()
                self._start_run(self.run_index + 1)
                return Transition(reward_value, False, False)
            self.ended = True
            self.native_done = run_terminated
            self.terminated = run_terminated
            self.truncated = run_truncated
            return Transition(reward_value, run_terminated, run_truncated, policy_stop=policy_stop)
        return Transition(reward_value, False, False)

    def _opponent_team(self):
        """Display-only upcoming opponent team from the frozen generator (never in observation)."""
        try:
            opponents = getattr(self.env, 'opponents', None) or []
            if not opponents:
                return []
            turn = int(getattr(self.env.player, 'turn', 1))
            index = max(0, min(len(opponents) - 1, turn - 1))
            opponent = opponents[index]
            slots = getattr(opponent, 'team', None)
            if slots is None:
                slots = opponent or []
            out = []
            for slot in slots:
                pet = getattr(slot, 'pet', None)
                if pet is None or getattr(pet, 'name', 'pet-none') == 'pet-none':
                    out.append(None)
                else:
                    out.append({'name': getattr(pet, 'name', None),
                                'attack': float(getattr(pet, 'attack', 0)),
                                'health': float(getattr(pet, 'health', 0)),
                                'status': getattr(pet, 'status', None)})
            return out
        except Exception:
            return []

    def frame(self):
        """Live audit-video frame: Super-Auto-Pets-style board drawn from the live state."""
        view = dict(self._snapshot())
        view['opponent_team'] = self._opponent_team()
        view.update({
            'env_id': self.instance.get('env_id', ''), 'steps': self.steps,
            'ended': self.ended, 'success': self.success(),
            'last_action': getattr(self, '_last_action', None),
            'caption': 'LIVE AUDIT - SAPAI-GYM + SAPAI@E4C2496D - RUN %d/%d - STEP %d' % (
                self.run_index + 1, self.runs, self.steps),
        })
        return np.asarray(render(view), dtype=np.uint8)

    def success(self):
        if len(self.run_results) < self.runs:
            return False
        return bool(sum(r['won'] for r in self.run_results) >= self.runs_required)

    def metrics(self):
        success = int(self.success())
        last = self.run_results[-1] if self.run_results else {'wins': self._wins, 'lives': self._lives,
                                                              'losses': self._losses, 'terminated': int(self.native_done)}
        return {'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total_reward,
                'wins': int(last['wins']), 'lives': int(last['lives']),
                'turn': self._turn, 'target_wins': self.target_wins,
                'losses': int(last['losses']), 'max_losses': self.max_losses,
                'runs_played': len(self.run_results), 'runs_total': self.runs,
                'runs_won': sum(r['won'] for r in self.run_results),
                'runs_required_success': self.runs_required,
                'native_done': bool(self.native_done)}

    def fingerprint(self):
        observation = self.observe()
        return state_hash({'adapter': 'sapai', 'family': self.instance['family'],
                           'seed': self.seed, 'runs': self.runs,
                           'run_seeds': list(self.run_seeds),
                           'target_wins': self.target_wins,
                           'max_losses': self.max_losses,
                           'steps': self.steps, 'obs': observation})

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
