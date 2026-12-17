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
import pathlib
import sqlite3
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



# ---- authored duel-field display (structured observation visualisation) ----
FONT_CANDIDATES = [
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
]
PHASES = {0: 'DRAW PHASE', 1: 'STANDBY PHASE', 2: 'MAIN PHASE 1', 3: 'BATTLE START',
          4: 'BATTLE STEP', 5: 'BATTLE PHASE', 6: 'MAIN PHASE 2', 7: 'END PHASE'}
FONT_KIND = {
    'monster': ((255, 176, 68), (150, 86, 20)),
    'spell': ((74, 168, 112), (30, 90, 50)),
    'trap': ((214, 92, 168), (120, 36, 92)),
    'fusion': ((176, 106, 214), (86, 34, 120)),
    'synchro': ((238, 238, 238), (90, 90, 90)),
    'xyz': ((34, 34, 40), (220, 200, 120)),
    'link': ((60, 110, 200), (20, 50, 120)),
    'unknown': ((180, 180, 180), (90, 90, 90)),
}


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


def txt(dr, xy, s, size=14, fill=(240, 240, 245), anchor=None):
    dr.text(xy, str(s), font=font(size), fill=fill, anchor=anchor)


class CardDB:
    def __init__(self, root):
        self.root = str(root)
        self.codes = []
        cl = os.path.join(self.root, 'scripts', 'code_list.txt')
        if os.path.isfile(cl):
            with open(cl, 'r', encoding='utf-8', errors='ignore') as fh:
                for line in fh:
                    parts = line.split()
                    if parts:
                        self.codes.append(parts[0])
        self.conn = None
        dbp = os.path.join(self.root, 'assets', 'locale', 'en', 'cards.cdb')
        if os.path.isfile(dbp):
            try:
                self.conn = sqlite3.connect(pathlib.Path(dbp).resolve().as_uri() + '?mode=ro', uri=True)
            except Exception:
                self.conn = None
        self._cache = {}

    def info(self, cid):
        cid = int(cid or 0)
        if cid <= 0 or cid > len(self.codes):
            return None, 'unknown'
        code = self.codes[cid - 1]
        if code in self._cache:
            return self._cache[code]
        name, kind = None, 'unknown'
        if self.conn is not None:
            try:
                row = self.conn.execute('select t.name, d.type from datas d join texts t on t.id = d.id where d.id = ?', (int(code),)).fetchone()
            except Exception:
                row = None
            if row:
                name = row[0]
                t = int(row[1] or 0)
                if t & 0x1:
                    kind = 'monster'
                    if t & 0x40:
                        kind = 'fusion'
                    elif t & 0x2000:
                        kind = 'synchro'
                    elif t & 0x800000:
                        kind = 'xyz'
                    elif t & 0x1000000:
                        kind = 'link'
                elif t & 0x2:
                    kind = 'spell'
                elif t & 0x4:
                    kind = 'trap'
        self._cache[code] = (name, kind)
        return name, kind

    def name(self, cid):
        return self.info(cid)[0]


def _arr0(value):
    a = np.asarray(value)
    if a.ndim and a.shape[0] == 1:
        return a[0]
    return a


def _vi(value):
    if isinstance(value, np.ndarray):
        return value.ravel()[0] if value.size else 0
    if isinstance(value, (list, tuple)):
        return value[0] if value else 0
    return value


def _s16(hi, lo):
    v = (int(hi) << 8) | int(lo)
    return v - 0x10000 if v >= 0x8000 else v


def decode(obs, info, db):
    cards = _arr0(obs['cards_']).astype(int) if 'cards_' in obs else np.zeros((0, 41), int)
    g = _arr0(obs['global_']).astype(int) if 'global_' in obs else np.zeros((23,), int)
    counts = [int(g[8 + i]) if 8 + i < len(g) else 0 for i in range(14)]
    actor = int(_vi(info.get('to_play', 0)))
    lp_actor = int(g[0]) * 256 + int(g[1])
    lp_other = int(g[2]) * 256 + int(g[3])

    def card_of(row):
        # ygoenv's cards_ mode does not write card ids (only spec/action rows carry ids);
        # visible cards are identified by their feature vector, hidden ones are all-zero.
        cid = (int(row[0]) << 8) | int(row[1])
        visible = any(int(row[i]) for i in range(7, 40))
        if not visible and cid == 0:
            return {'hidden': True, 'name': None, 'kind': 'hidden', 'atk': None, 'def': None, 'level': 0}
        name, kind = db.info(cid) if cid else (None, 'unknown')
        atk = _s16(row[12], row[13])
        df = _s16(row[14], row[15])
        lvl = int(row[9])
        if kind == 'unknown':
            kind = 'monster' if (lvl or atk or df) else 'spell'
        if not name:
            name = ('Lv %d' % lvl) if kind == 'monster' else 'Spell / Trap'
        return {'hidden': False, 'name': name, 'kind': kind, 'atk': atk, 'def': df, 'level': lvl}

    pos = 0
    players = []
    for sec in range(2):
        zones = {}
        for zi, zname in enumerate(('deck', 'hand', 'mzone', 'szone', 'grave', 'removed', 'extra')):
            n = counts[sec * 7 + zi] if sec * 7 + zi < len(counts) else 0
            lst = []
            for _ in range(n):
                if pos < len(cards):
                    lst.append(card_of(cards[pos]))
                pos += 1
            zones[zname] = lst
        players.append(zones)
    if actor == 0:
        your, opp, lp_you, lp_opp = players[0], players[1], lp_actor, lp_other
    else:
        your, opp, lp_you, lp_opp = players[1], players[0], lp_other, lp_actor

    options = []
    nopt = int(_vi(info.get('num_options', 0)))
    if 'actions_' in obs:
        acts = _arr0(obs['actions_']).astype(int)
        for i in range(min(nopt, len(acts))):
            b = acts[i]
            if not bool(np.asarray(b).any()):
                continue
            cid = (int(b[1]) << 8) | int(b[2])
            name = db.name(cid) if cid else None
            if name:
                label = name
            elif len(b) > 5 and int(b[5]) == 1:
                label = 'Done'
            else:
                label = f'Option {i}'
            options.append({'index': i, 'label': label})
    return {'actor': actor, 'lp_you': lp_you, 'lp_opp': lp_opp,
            'turn': int(g[4]) if len(g) > 4 else 0, 'phase': int(g[5]) if len(g) > 5 else 0,
            'your': your, 'opp': opp, 'options': options, 'num_options': nopt}


def _back(dr, x, y, w, h):
    dr.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=(32, 52, 128), outline=(226, 200, 120), width=2)
    dr.ellipse([x + w * 0.22, y + h * 0.14, x + w * 0.78, y + h * 0.86], outline=(88, 120, 200), width=2)
    dr.ellipse([x + w * 0.36, y + h * 0.32, x + w * 0.64, y + h * 0.68], fill=(24, 40, 104), outline=(120, 150, 220), width=1)


def _card(dr, x, y, w, h, card, small=False):
    if card.get('hidden'):
        _back(dr, x, y, w, h)
        return
    kind = card.get('kind') or 'unknown'
    face, edge = FONT_KIND.get(kind, FONT_KIND['unknown'])
    dr.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=face, outline=edge, width=2)
    dr.rounded_rectangle([x + 3, y + 3, x + w - 3, y + h - 3], radius=2, fill=(248, 244, 228), outline=edge, width=1)
    name = card.get('name') or ''
    fs = max(7, int(w / 7))
    if not small and card.get('kind', '').startswith(('monster', 'fusion', 'synchro', 'xyz', 'link')):
        # star row
        lvl = min(12, int(card.get('level') or 0))
        for i in range(lvl):
            sx = x + w - 8 - (i % 6) * 7
            sy = y + 5 + (i // 6) * 7
            dr.ellipse([sx - 2, sy - 2, sx + 2, sy + 2], fill=(230, 170, 40), outline=(120, 80, 20))
        lines = _wrap(name, max(5, int((w - 10) / (fs * 0.58))))
        for li, line in enumerate(lines[:3]):
            dr.text((x + w / 2, y + h * 0.32 + li * (fs + 1)), line, font=font(fs), fill=(40, 32, 20), anchor='mm')
        if not small:
            stat = f"{card.get('atk', 0)}/{card.get('def', 0)}"
            dr.text((x + w - 4, y + h - 5), stat, font=font(max(6, int(fs * 0.9))), fill=(150, 60, 10), anchor='rs')
    else:
        lines = _wrap(name, max(5, int((w - 10) / (fs * 0.58))))
        ty = y + (h / 2 - (len(lines[:2]) * (fs + 1)) / 2) if small else y + h * 0.36
        for li, line in enumerate(lines[:2]):
            dr.text((x + w / 2, ty + li * (fs + 1)), line, font=font(fs), fill=(40, 32, 20), anchor='mm')


def _wrap(name, maxchars):
    words = str(name or '').split()
    lines, cur = [], ''
    for w in words:
        while len(w) > maxchars:
            if cur:
                lines.append(cur)
                cur = ''
            lines.append(w[:maxchars])
            w = w[maxchars:]
        trial = (cur + ' ' + w).strip()
        if len(trial) <= maxchars:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines or ['']


def _zone(dr, x, y, w, h):
    dr.rounded_rectangle([x, y, x + w, y + h], radius=4, outline=(150, 168, 140), width=2)


def _pile(dr, x, y, label, count, back=True):
    w, h = 92, 56
    dr.rounded_rectangle([x, y, x + w, y + h], radius=6, fill=(56, 72, 58), outline=(140, 158, 132), width=2)
    if count:
        _back(dr, x + 6, y + 8, 26, 36)
    txt(dr, (x + w - 8, y + 6), str(count), 16, (255, 240, 190), anchor='ra')
    txt(dr, (x + 8, y + h - 16), label, 11, (210, 225, 205))


def render(view):
    W, H = 800, 480
    img = Image.new('RGB', (W, H), (12, 18, 38))
    dr = ImageDraw.Draw(img)
    # header
    dr.rectangle([0, 0, W, 56], fill=(14, 24, 52))
    dr.rounded_rectangle([14, 6, 330, 50], radius=10, fill=(26, 44, 88), outline=(230, 200, 110), width=2)
    txt(dr, (26, 10), 'YOU', 14, (200, 220, 255))
    txt(dr, (26, 26), f"LP {view.get('lp_you', 8000)}", 22, (255, 255, 255))
    hp = view.get('lp_you', 8000)
    dr.rounded_rectangle([190, 32, 318, 44], radius=5, fill=(30, 30, 40), outline=(200, 210, 230))
    dr.rounded_rectangle([191, 33, 191 + int(125 * max(0, min(1, hp / 8000))), 43], radius=4, fill=(90, 200, 120))
    dr.rounded_rectangle([470, 6, 786, 50], radius=10, fill=(74, 30, 44), outline=(230, 200, 110), width=2)
    txt(dr, (758, 10), 'OPPONENT', 14, (255, 220, 220), anchor='ra')
    txt(dr, (758, 26), f"LP {view.get('lp_opp', 8000)}", 22, (255, 255, 255), anchor='ra')
    dr.rounded_rectangle([482, 32, 610, 44], radius=5, fill=(30, 30, 40), outline=(200, 210, 230))
    dr.rounded_rectangle([483, 33, 483 + int(125 * max(0, min(1, view.get('lp_opp', 8000) / 8000))), 43], radius=4, fill=(230, 100, 100))
    ph = PHASES.get(int(view.get('phase', -1)), f"PHASE {view.get('phase', 0)}")
    txt(dr, (400, 8), f"TURN {view.get('turn', 1)}", 20, (255, 240, 190), anchor='ma')
    txt(dr, (400, 34), ph, 13, (200, 215, 240), anchor='ma')
    # duel mat
    dr.rounded_rectangle([24, 58, 776, 392], radius=18, fill=(96, 116, 88), outline=(214, 200, 156), width=3)
    dr.rounded_rectangle([34, 66, 766, 384], radius=14, outline=(140, 160, 130), width=1)
    your = view.get('your') or {}
    opp = view.get('opp') or {}
    # zone columns
    cols = [190 + i * 82 for i in range(5)]
    for label, row_y, mrow, srow in (('OPP', 86, 150, 84), ('YOU', 268, 332, 266)):
        pass
    # rows: opponent S/T, opponent M, your M, your S/T
    for i, x in enumerate(cols):
        for y in (70, 140, 252, 322):
            _zone(dr, x, y, 66, 62)
    # piles
    _pile(dr, 40, 70, 'OPP DECK', len(opp.get('deck') or []))
    _pile(dr, 40, 150, 'OPP EXTRA', len(opp.get('extra') or []))
    _pile(dr, 40, 252, 'YOUR DECK', len(your.get('deck') or []))
    _pile(dr, 40, 322, 'YOUR EXTRA', len(your.get('extra') or []))
    _pile(dr, 668, 70, 'OPP GRAVE', len(opp.get('grave') or []))
    _pile(dr, 668, 150, 'OPP BANISH', len(opp.get('removed') or []))
    _pile(dr, 668, 252, 'YOUR GRAVE', len(your.get('grave') or []))
    _pile(dr, 668, 322, 'YOUR BANISH', len(your.get('removed') or []))
    # center info
    txt(dr, (400, 198), f"LEGAL OPTIONS: {view.get('num_options', 0)}", 15, (255, 245, 200), anchor='ma')
    txt(dr, (400, 218), f"last move: {str(view.get('last_action') or '-')[:40]}", 12, (225, 235, 220), anchor='ma')
    # cards on field
    def place(zones_cards, row_y):
        for i, card in enumerate((zones_cards or [])[:5]):
            _card(dr, cols[i] + 3, row_y + 1, 60, 58, card)
    place(opp.get('szone'), 70)
    place(opp.get('mzone'), 140)
    place(your.get('mzone'), 252)
    place(your.get('szone'), 322)
    # hands at bottom
    dr.rectangle([0, 396, W, 432], fill=(10, 16, 34))
    hand = your.get('hand') or []
    for i, card in enumerate(hand[:12]):
        _card(dr, 24 + i * 36, 398, 32, 32, card, small=True)
    txt(dr, (W - 16, 400), f"OPP hand {len(opp.get('hand') or [])}  ·  YOUR hand {len(hand)}  ·  OPP deck {len(opp.get('deck') or [])}", 12, (190, 205, 230), anchor='ra')
    # current options preview
    labels = [o.get('label') for o in (view.get('options') or []) if o.get('label')]
    if labels:
        txt(dr, (16, 434), 'options: ' + ' | '.join(str(x) for x in labels[:6])[:120], 11, (180, 200, 225))
    if view.get('ended'):
        win = bool(view.get('success'))
        col = (40, 140, 80) if win else (170, 50, 60)
        dr.rounded_rectangle([230, 170, 570, 270], radius=26, fill=col, outline=(255, 240, 190), width=4)
        txt(dr, (400, 220), 'YOU WIN!' if win else 'YOU LOSE', 46, (255, 255, 255), anchor='mm')
    dr.rectangle([0, H - 22, W, H], fill=(8, 12, 26))
    txt(dr, (8, H - 19), view.get('caption', 'YGOEnv'), 11, (185, 195, 215))
    return img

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
        import ygoenv
        from ygoenv.ygopro import init_module

        self._ygoenv = ygoenv
        self._root = Path(directory)
        db_path = self._root / 'assets/locale/en/cards.cdb'
        code_list = self._root / 'scripts/code_list.txt'
        decks = {p.stem: str(p) for p in (self._root / 'assets/deck').glob('*.ydk')}
        self.duels_total = int(instance.get('duels_total') or 1)
        self.duels_required = int(instance.get('duels_required') or 1)
        self.phase_max_steps = int(instance['phase_max_steps'])
        self.max_steps = int(instance['native_max_steps'])
        self.duel_seeds = list(instance.get('duel_seeds') or [int(instance['seed'])] * self.duels_total)
        self.duel_decks = list(instance.get('duel_decks') or [instance['deck1']] * self.duels_total)
        self.opponent_deck = instance['deck2']
        for name in [instance['deck1'], instance['deck2']] + self.duel_decks:
            if name not in decks:
                raise ValueError('unknown YGOEnv deck: ' + str(name))
        if self.opponent == 'pretrained':
            checkpoint = instance.get('opponent_checkpoint')
            if not checkpoint or not Path(checkpoint).is_file():
                raise ValueError('YGOEnv pretrained opponent checkpoint missing: ' + str(checkpoint))
            if self.play_mode != 'self':
                raise ValueError('YGOEnv pretrained opponent requires play_mode self')
            self._checkpoint = Path(checkpoint)
        else:
            if self.play_mode == 'self':
                raise ValueError('YGOEnv self play requires the pretrained opponent')
            self._checkpoint = None
        init_module(str(db_path), str(code_list), decks)
        self._jnp = None
        self._step_fn = None
        self._params = None
        self._init_rstate = None
        self._rstate = None
        self.steps = 0
        self.duel_index = -1
        self.duel_steps = 0
        self.duel_results = []
        self.duel_reward = 0.0
        self.total_reward = 0.0
        self.duel_winner = None
        self.duel_native_done = False
        self.duel_final_reward = None
        self.duel_win_reason = None
        self.ended = False
        self.native_done = False
        self.truncated = False
        self.winner = None
        self.final_reward = None
        self.win_reason = None
        self._recent = []
        self._last_action = None
        self._last_label = None
        self.obs = {}
        self.info = {}
        self._start_duel(0)

    def _load_pretrained(self, checkpoint):
        import jax
        import jax.numpy as jnp
        import flax

        if str(self._root) not in sys.path:
            sys.path.append(str(self._root))
        from ygoai.rl.jax.agent import RNNAgent, ModelArgs

        agent = RNNAgent(**asdict(ModelArgs()), embedding_shape=None)
        key = jax.random.PRNGKey(int(self.duel_seeds[0]))
        sample_obs = jax.tree.map(lambda x: jnp.array([x]), self.env.observation_space.sample())
        rstate = agent.init_rnn_state(1)
        params = jax.jit(agent.init)(key, sample_obs, rstate)
        params = flax.serialization.from_bytes(params, checkpoint.read_bytes())
        params = jax.device_put(params)

        @jax.jit
        def step_fn(params, rstate, obs):
            next_rstate, logits, value = agent.apply(params, obs, rstate)[:3]
            return next_rstate, jax.nn.softmax(logits, axis=-1)

        self._jnp = jnp
        self._step_fn = step_fn
        self._params = params
        self._init_rstate = agent.init_rnn_state

    def _model_action(self):
        if self._step_fn is None:
            raise ValueError('no opponent policy loaded')
        jnp = self._jnp
        obs = {k: jnp.asarray(np.asarray(v)) for k, v in self.obs.items() if k in OBS_KEYS}
        rstate, probs = self._step_fn(self._params, self._rstate, obs)
        self._rstate = rstate
        return int(np.argmax(np.asarray(probs)[0]))

    def _start_duel(self, index):
        self.duel_index = index
        self.duel_steps = 0
        self.duel_reward = 0.0
        self.duel_winner = None
        self.duel_native_done = False
        self.duel_final_reward = None
        self.duel_win_reason = None
        deck = self.duel_decks[index]
        seed = int(self.duel_seeds[index])
        self.env = self._ygoenv.make(
            task_id=self.instance['native_env_id'], env_type='gymnasium', num_envs=1, num_threads=1,
            seed=seed, deck1=deck, deck2=self.opponent_deck, player=0,
            max_options=int(self.instance['max_options']),
            n_history_actions=int(self.instance['n_history_actions']),
            play_mode=self.play_mode, async_reset=False, verbose=False, record=False)
        obs, info = self.env.reset()
        self.obs, self.info = obs, info
        if self.opponent == 'pretrained':
            if self._step_fn is None:
                self._load_pretrained(self._checkpoint)
            self._rstate = self._init_rstate(1)
            if self._to_play() != 0:
                self._advance_opponent()

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=False, action_mode='text', native_truncation=True).to_dict(),
                'action_schema': {'type': 'string', 'pattern': r'^[0-9]+$', 'max_length': 4},
                'observation': 'Native ygoenv observation dictionary (cards_/global_/actions_/h_actions_/mask_) as JSON plus the legal option indices and duel progress.'}

    def _to_play(self):
        return int(_idx(self.info.get('to_play', 0)))

    def _num_options(self):
        return int(_idx(self.info['num_options']))

    def observe(self):
        return {'observation': {k: _jsonable(self.obs[k]) for k in OBS_KEYS if k in self.obs},
                'legal_actions': list(range(self._num_options())),
                'to_play': self._to_play(), 'agent_seat': 0,
                'steps_left': max(0, self.phase_max_steps - self.duel_steps),
                'duel': self.duel_index + 1, 'duels_total': self.duels_total,
                'duels_required': self.duels_required,
                'duel_wins': [r['won'] for r in self.duel_results],
                'completed_duels': [{'won': r['won'], 'steps': r['steps']} for r in self.duel_results]}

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
        self.duel_reward += reward
        self.total_reward += reward
        self._recent.append({'step': self.steps, 'seat': acting, 'action': int(action),
                             'options': n_before, 'reward': reward})
        self._recent = self._recent[-8:]
        if done:
            self.duel_native_done = True
            self.duel_final_reward = self.duel_reward
            if self.play_mode == 'self':
                self.duel_winner = acting if self.duel_final_reward > 0 else 1 - acting
            else:
                self.duel_winner = 0 if self.duel_final_reward > 0 else 1
            if 'win_reason' in self.info:
                self.duel_win_reason = int(_idx(self.info['win_reason']))
        return reward

    def _advance_opponent(self):
        guard = 0
        while not self.duel_native_done and self._to_play() != 0:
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
        labels = self._option_labels()
        self._last_label = labels.get(index, 'Option %d' % index)
        if self._to_play() != 0:
            self._advance_opponent()
        reward = self._env_step(index)
        self.steps += 1
        self.duel_steps += 1
        if not self.duel_native_done and self.play_mode == 'self':
            self._advance_opponent()
        duel_truncated = bool(not self.duel_native_done and self.duel_steps >= self.phase_max_steps)
        if self.duel_native_done or duel_truncated:
            won = int(self.duel_native_done and self.duel_winner == 0)
            self.duel_results.append({'won': won, 'terminated': int(self.duel_native_done),
                                      'steps': self.duel_steps})
            if self.duel_index + 1 < self.duels_total:
                self._start_duel(self.duel_index + 1)
                return Transition(reward, False, False)
            self.ended = True
            self.native_done = bool(self.duel_native_done)
            self.truncated = duel_truncated
            self.winner = self.duel_winner
            self.final_reward = self.duel_final_reward
            self.win_reason = self.duel_win_reason
            return Transition(reward, bool(self.duel_native_done), duel_truncated)
        return Transition(reward, False, False)


    def _db(self):
        if getattr(self, '_carddb', None) is None:
            self._carddb = CardDB(os.environ.get('YGO_DIR', '/srv/ygo-agent'))
        return self._carddb

    def _option_labels(self):
        labels = {}
        if 'actions_' in self.obs:
            acts = np.asarray(_arr0(self.obs['actions_'])).astype(int)
            db = self._db()
            for i in range(min(self._num_options(), len(acts))):
                b = acts[i]
                if not bool(np.asarray(b).any()):
                    continue
                cid = (int(b[1]) << 8) | int(b[2])
                name = db.name(cid) if cid else None
                labels[i] = name if name else ('Done' if len(b) > 5 and int(b[5]) == 1 else 'Option %d' % i)
        return labels

    def frame(self):
        """Live audit-video frame: YGO duel field decoded from the live structured observation."""
        view = decode(self.obs, self.info, self._db())
        view.update({
            'env_id': self.instance.get('env_id', ''), 'steps': self.steps,
            'ended': self.ended, 'success': self.success(),
            'last_action': getattr(self, '_last_label', None),
            'caption': 'LIVE AUDIT - YGOENV (YGO-AGENT PINNED) - %s vs %s - DUEL %d/%d - STEP %d' % (
                self.opponent, self.play_mode, self.duel_index + 1, self.duels_total, self.steps),
        })
        return np.asarray(render(view), dtype=np.uint8)

    def success(self):
        if len(self.duel_results) < self.duels_total:
            return False
        return bool(sum(r['won'] for r in self.duel_results) >= self.duels_required)

    def metrics(self):
        success = int(self.success())
        return {'success': success, 'completion_score': 100 * success,
                'native_steps': self.steps, 'native_max_steps': self.max_steps,
                'native_return': self.total_reward,
                'final_reward': self.final_reward, 'winner': self.winner,
                'win_reason': self.win_reason, 'native_done': bool(self.native_done),
                'duels_played': len(self.duel_results), 'duels_total': self.duels_total,
                'duels_won': sum(r['won'] for r in self.duel_results),
                'duels_required': self.duels_required}

    def fingerprint(self):
        obs = self.obs
        summary = {}
        if isinstance(obs, dict):
            for k in OBS_KEYS:
                if k in obs:
                    summary[k] = int(np.asarray(obs[k]).sum())
        return state_hash({'adapter': 'ygoenv', 'family': self.instance['family'],
                           'seed': int(self.instance['seed']),
                           'duel_seeds': list(self.duel_seeds),
                           'duel_decks': list(self.duel_decks),
                           'steps': 0, 'to_play': self._to_play(),
                           'num_options': self._num_options(),
                           'obs': summary, 'terminated': self.duel_native_done,
                           'winner': self.duel_winner})

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
