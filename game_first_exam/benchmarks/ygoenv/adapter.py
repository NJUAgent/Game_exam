"""Thin YGOEnv adapter: Yu-Gi-Oh! (ygopro) through the ygoenv envpool environment.

Upstream: sbl1996/ygo-agent at the pinned commit (unmodified ygoenv package).
The adapter calls `ygoenv.ygopro.init_module` with the pinned card database,
code list and deck directory (as ygoai's init_ygopro does) and wraps
`ygoenv.make(task_id='YGOPro-v1', env_type='gymnasium', ...)`.
`play_mode` freezes the opponent seat inside the native engine: `random` for
the Blue-Eyes exam, `bot` (the native GreedyAI) for the mirror match. For the
multi-duel exams (`play_mode='self'`, `opponent='pretrained'`) the opponent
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
          4: 'BATTLE STEP', 5: 'DAMAGE STEP', 6: 'DAMAGE CALC', 7: 'BATTLE PHASE',
          8: 'MAIN PHASE 2', 9: 'END PHASE'}
FONT_KIND = {
    'monster': ((255, 176, 68), (150, 86, 20)),
    'spell': ((74, 168, 112), (30, 90, 50)),
    'trap': ((214, 92, 168), (120, 36, 92)),
    'fusion': ((176, 106, 214), (86, 34, 120)),
    'synchro': ((238, 238, 238), (90, 90, 90)),
    'xyz': ((34, 34, 40), (220, 200, 120)),
    'link': ((60, 110, 200), (20, 50, 120)),
    'unknown': ((180, 180, 180), (90, 90, 90)),
    'hidden': ((32, 52, 128), (226, 200, 120)),
}
# order of the encoding tables in ygoenv/ygopro/ygopro.h (sorted raw constants)
ATTRIBUTE_NAMES = ['None', 'Earth', 'Water', 'Fire', 'Wind', 'Light', 'Dark', 'Divine']
RACE_NAMES = ['None', 'Warrior', 'Spellcaster', 'Fairy', 'Fiend', 'Zombie', 'Machine', 'Aqua',
              'Pyro', 'Rock', 'Windbeast', 'Plant', 'Insect', 'Thunder', 'Dragon', 'Beast',
              'Beast Warrior', 'Dinosaur', 'Fish', 'Sea Serpent', 'Reptile', 'Psycho', 'Divine',
              'Creator God', 'Wyrm', 'Cyberse', 'Illusion']
TYPE_NAMES = ['Monster', 'Spell', 'Trap', 'Normal', 'Effect', 'Fusion', 'Ritual', 'Trap Monster',
              'Spirit', 'Union', 'Dual', 'Tuner', 'Synchro', 'Token', 'Quick-play', 'Continuous',
              'Equip', 'Field', 'Counter', 'Flip', 'Toon', 'XYZ', 'Pendulum', 'Special', 'Link']
TYPE_BITS = [0x1, 0x2, 0x4, 0x10, 0x20, 0x40, 0x80, 0x100, 0x200, 0x400, 0x800, 0x1000,
             0x2000, 0x4000, 0x10000, 0x20000, 0x40000, 0x80000, 0x100000, 0x200000,
             0x400000, 0x800000, 0x1000000, 0x2000000, 0x4000000]
ATTR_RAW_TO_ID = {0: 0, 1: 1, 2: 2, 4: 3, 8: 4, 16: 5, 32: 6, 64: 7}
RACE_RAW_TO_ID = {0: 0, 0x1: 1, 0x2: 2, 0x4: 3, 0x8: 4, 0x10: 5, 0x20: 6, 0x40: 7, 0x80: 8,
                  0x100: 9, 0x200: 10, 0x400: 11, 0x800: 12, 0x1000: 13, 0x2000: 14,
                  0x4000: 15, 0x8000: 16, 0x10000: 17, 0x20000: 18, 0x40000: 19,
                  0x80000: 20, 0x100000: 21, 0x200000: 22, 0x400000: 23, 0x800000: 24,
                  0x1000000: 25, 0x2000000: 26}
POSITION_NAMES = ['none', 'face-up attack', 'face-down attack', 'attack', 'face-up defense',
                  'face-up', 'face-down defense', 'face-down', 'defense']
LOC_BY_ID = {1: 'deck', 2: 'hand', 3: 'mzone', 4: 'szone', 5: 'grave', 6: 'removed', 7: 'extra'}
ACTION_MSGS = {1: 'IDLE COMMAND', 2: 'CHAIN', 3: 'SELECT CARD', 4: 'SELECT TRIBUTE',
               5: 'SELECT POSITION', 6: 'ACTIVATE EFFECT?', 7: 'YES / NO', 8: 'BATTLE COMMAND',
               9: 'SELECT UNUSED CARD', 10: 'SELECT OPTION', 11: 'SELECT PLACE',
               12: 'SELECT SUM', 13: 'SELECT DISFIELD', 14: 'ANNOUNCE ATTRIBUTE',
               15: 'ANNOUNCE NUMBER', 16: 'ANNOUNCE CARD'}
ACTION_ACTS = {0: 'None', 1: 'Set', 2: 'Change position', 3: 'Special Summon', 4: 'Normal Summon',
               5: 'Set', 6: 'Attack', 7: 'Direct attack', 8: 'Activate', 9: 'Cancel'}
ACTION_PHASES = {1: 'Enter Battle Phase', 2: 'Enter Main Phase 2', 3: 'End Turn'}
PLACE_NAMES = (['None'] + [f'm{i}' for i in range(1, 8)] + [f's{i}' for i in range(1, 9)] +
               [f'om{i}' for i in range(1, 8)] + [f'os{i}' for i in range(1, 9)])
SUBTYPE_LABELS = [(14, 'QUICK'), (15, 'CONT'), (16, 'EQUIP'), (17, 'FIELD'), (18, 'COUNTER'),
                  (6, 'RITUAL'), (3, 'NORMAL'), (4, 'EFFECT'), (9, 'UNION'), (10, 'DUAL'),
                  (11, 'TUNER'), (13, 'TOKEN'), (19, 'FLIP'), (20, 'TOON'), (22, 'PEND')]
KIND_GENERIC = {'monster': 'Monster', 'fusion': 'Fusion', 'synchro': 'Synchro', 'xyz': 'XYZ',
                'link': 'Link', 'spell': 'Spell', 'trap': 'Trap', 'unknown': 'Card'}
ATTR_LETTER = {'Earth': 'E', 'Water': 'W', 'Fire': 'F', 'Wind': 'I', 'Light': 'L', 'Dark': 'D',
               'Divine': 'V'}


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
        self.code_to_cid = {}
        cl = os.path.join(self.root, 'scripts', 'code_list.txt')
        if os.path.isfile(cl):
            with open(cl, 'r', encoding='utf-8', errors='ignore') as fh:
                for line in fh:
                    parts = line.split()
                    if parts:
                        cid = len(self.codes) + 1
                        self.codes.append(parts[0])
                        try:
                            self.code_to_cid[int(parts[0])] = cid
                        except ValueError:
                            pass
        self.conn = None
        dbp = os.path.join(self.root, 'assets', 'locale', 'en', 'cards.cdb')
        if os.path.isfile(dbp):
            try:
                self.conn = sqlite3.connect(pathlib.Path(dbp).resolve().as_uri() + '?mode=ro', uri=True)
            except Exception:
                self.conn = None
        self._cache = {}
        self._raw_cache = {}
        self._deck_cache = {}
        self._map_cache = {}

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
                    elif t & 0x4000000:
                        kind = 'link'
                elif t & 0x2:
                    kind = 'spell'
                elif t & 0x4:
                    kind = 'trap'
        self._cache[code] = (name, kind)
        return name, kind

    def name(self, cid):
        return self.info(cid)[0]

    def raw(self, cid):
        cid = int(cid or 0)
        if cid <= 0 or cid > len(self.codes):
            return None
        code = self.codes[cid - 1]
        if code in self._raw_cache:
            return self._raw_cache[code]
        info = None
        if self.conn is not None:
            try:
                row = self.conn.execute(
                    'select t.name, d.type, d.attribute, d.race, d.level, d.atk, d.def '
                    'from datas d join texts t on t.id = d.id where d.id = ?', (int(code),)).fetchone()
            except Exception:
                row = None
            if row:
                info = {'name': row[0], 'type': int(row[1] or 0), 'attribute': int(row[2] or 0),
                        'race': int(row[3] or 0), 'level': int(row[4] or 0),
                        'atk': int(row[5] if row[5] is not None else 0),
                        'def': int(row[6] if row[6] is not None else 0), 'cid': cid}
        self._raw_cache[code] = info
        return info

    def deck_cards(self, deck_names):
        key = tuple(n for n in (deck_names or []) if n)
        if key in self._deck_cache:
            return self._deck_cache[key]
        cids = set()
        for name in key:
            path = os.path.join(self.root, 'assets', 'deck', str(name) + '.ydk')
            if not os.path.isfile(path):
                continue
            try:
                with open(path, 'r', encoding='utf-8', errors='ignore') as fh:
                    for line in fh:
                        line = line.strip()
                        if not line or line.startswith('#') or line.startswith('!'):
                            continue
                        try:
                            code = int(line)
                        except ValueError:
                            continue
                        cid = self.code_to_cid.get(code)
                        if cid:
                            cids.add(cid)
            except Exception:
                continue
        cards = []
        for cid in sorted(cids):
            info = self.raw(cid)
            if info:
                cards.append(info)
        self._deck_cache[key] = cards
        return cards

    def deck_maps(self, deck_names):
        key = tuple(n for n in (deck_names or []) if n)
        if key in self._map_cache:
            return self._map_cache[key]
        exact, relaxed = {}, {}
        for info in self.deck_cards(key):
            ex, rel = _candidate_signature(info)
            exact.setdefault(ex, set()).add(info['name'])
            relaxed.setdefault(rel, set()).add(info['name'])
        out = (exact, relaxed)
        self._map_cache[key] = out
        return out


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


def _type_tuple(row):
    return tuple(1 if int(row[16 + j]) else 0 for j in range(len(TYPE_NAMES)))


def _type_tuple_raw(raw_type):
    return tuple(1 if (int(raw_type or 0) & bit) else 0 for bit in TYPE_BITS)


def _kind_from_types(t):
    if not any(t):
        return 'unknown'
    if t[1]:
        return 'spell'
    if t[2]:
        return 'trap'
    if t[24]:
        return 'link'
    if t[21]:
        return 'xyz'
    if t[12]:
        return 'synchro'
    if t[5]:
        return 'fusion'
    if t[0]:
        return 'monster'
    return 'unknown'


def _subtype_from_types(t, kind):
    if kind in ('link', 'xyz', 'synchro', 'fusion'):
        return {'link': 'LINK', 'xyz': 'XYZ', 'synchro': 'SYNCHRO', 'fusion': 'FUSION'}[kind]
    for idx, label in SUBTYPE_LABELS:
        if t[idx]:
            return label
    return {'monster': 'MONSTER', 'spell': 'SPELL', 'trap': 'TRAP'}.get(kind, '')


def _candidate_signature(info):
    types = _type_tuple_raw(info['type'])
    kind = _kind_from_types(types)
    attr = ATTR_RAW_TO_ID.get(int(info['attribute'] or 0), 0)
    race = RACE_RAW_TO_ID.get(int(info['race'] or 0), 0)
    level = int(info['level'] or 0)
    atk = int(info['atk'] if info['atk'] is not None else 0)
    df = int(info['def'] if info['def'] is not None else 0)
    relaxed = (types, attr, race, level)
    if kind == 'link':
        return (types, attr, race, level, atk, None), relaxed
    return (types, attr, race, level, atk, df), relaxed


def _parse_action_row(b, i):
    b = [int(x) for x in b]
    return {
        'index': i,
        'spec': b[0] if len(b) > 0 else 0,
        'cid': ((b[1] << 8) | b[2]) if len(b) > 2 else 0,
        'msg': b[3] if len(b) > 3 else 0,
        'act': b[4] if len(b) > 4 else 0,
        'finish': b[5] if len(b) > 5 else 0,
        'effect': b[6] if len(b) > 6 else 0,
        'phase': b[7] if len(b) > 7 else 0,
        'position': b[8] if len(b) > 8 else 0,
        'number': b[9] if len(b) > 9 else 0,
        'place': b[10] if len(b) > 10 else 0,
        'attrib': b[11] if len(b) > 11 else 0,
    }


def _action_label(a, name):
    msg, act, finish = a['msg'], a['act'], a['finish']
    msg_name = ACTION_MSGS.get(msg, f'OPTION {a["index"]}')
    if msg in (3, 4, 9, 12) and finish:
        return 'Confirm selection'
    if msg in (6, 7):
        if act == 9:
            return 'No / Cancel'
        if name:
            return f'Yes: {name}'
        return 'Yes'
    if msg in (1, 2, 8):
        if act == 9:
            return 'Cancel'
        if act == 0:
            if a['phase'] in ACTION_PHASES:
                return ACTION_PHASES[a['phase']]
            return msg_name
        label = ACTION_ACTS.get(act, 'Action')
        return f'{label}: {name}' if name else label
    if msg == 5:
        pos = POSITION_NAMES[a['position']] if 0 <= a['position'] < len(POSITION_NAMES) else str(a['position'])
        return f'{name or "Card"} -> {pos}'
    if msg in (11, 13):
        place = PLACE_NAMES[a['place']] if 0 <= a['place'] < len(PLACE_NAMES) else str(a['place'])
        return f'{"Place" if msg == 11 else "Disfield"} {place}'
    if msg in (3, 4, 9, 12):
        if name:
            return name
        return f'{msg_name} {a["index"]}'
    if msg == 10:
        return f'Option {a["index"]}' + (f': {name}' if name else '')
    if msg == 14:
        attr = ATTRIBUTE_NAMES[a['attrib']] if 0 <= a['attrib'] < len(ATTRIBUTE_NAMES) else str(a['attrib'])
        return f'Attribute: {attr}'
    if msg == 15:
        return f'Number: {a["number"]}'
    if msg == 16:
        return name or 'Announce card'
    if name:
        return f'{msg_name}: {name}'
    return f'Option {a["index"]}'


def _field_slots(zone_cards):
    slots = [None] * 5
    overlays = [0] * 5
    for card in zone_cards:
        seq = int(card.get('seq', -1))
        if card.get('overlay'):
            if 0 <= seq < 5:
                overlays[seq] += 1
            continue
        idx = seq if 0 <= seq < 5 else next((i for i in range(5) if slots[i] is None), -1)
        if idx >= 0 and slots[idx] is None:
            slots[idx] = card
    for i, card in enumerate(slots):
        if card is not None and overlays[i]:
            card['overlays'] = overlays[i]
    return slots


def decode(obs, info, db, deck_names=None):
    cards = _arr0(obs['cards_']).astype(int) if 'cards_' in obs else np.zeros((0, 41), int)
    g = _arr0(obs['global_']).astype(int) if 'global_' in obs else np.zeros((23,), int)
    counts = [int(g[8 + i]) if 8 + i < len(g) else 0 for i in range(14)]
    actor = int(_vi(info.get('to_play', 0)))
    lp_actor = int(g[0]) * 256 + int(g[1])
    lp_other = int(g[2]) * 256 + int(g[3])
    exact_map, relaxed_map = db.deck_maps(deck_names or [])

    # parse action rows before cards, so action card ids can name cards on the board
    raw_actions = []
    num_options = int(_vi(info.get('num_options', 0)))
    if 'actions_' in obs:
        acts = _arr0(obs['actions_']).astype(int)
        for i in range(min(num_options, len(acts))):
            b = acts[i]
            if not bool(np.asarray(b).any()):
                continue
            raw_actions.append(_parse_action_row(b, i))
    spec_to_cid = {}
    for a in raw_actions:
        if a['spec'] > 0 and a['cid'] > 0 and a['spec'] <= len(cards):
            spec_to_cid[a['spec']] = a['cid']

    parsed = []
    pos = 0
    for sec in range(2):
        for zi, zname in enumerate(('deck', 'hand', 'mzone', 'szone', 'grave', 'removed', 'extra')):
            n = counts[sec * 7 + zi] if sec * 7 + zi < len(counts) else 0
            for _ in range(n):
                if pos >= len(cards):
                    parsed.append((zname, None))
                    continue
                row = cards[pos]
                hidden = not (any(int(x) for x in row[7:41]) or int(row[0]) or int(row[1]))
                if hidden:
                    card = {'hidden': True, 'name': None, 'kind': 'hidden', 'subtype': 'HIDDEN',
                            'attribute': 'None', 'race': 'None', 'level': 0, 'atk': None, 'def': None,
                            'position': POSITION_NAMES[int(row[5])] if 0 <= int(row[5]) < len(POSITION_NAMES) else 'face-down',
                            'face_down': True, 'overlay': bool(int(row[6])),
                            'seq': int(row[3]) - 1 if int(row[2]) in (3, 4, 5) else -1,
                            'location': LOC_BY_ID.get(int(row[2]), zname), 'row_index': pos,
                            'overlays': 0, 'counter': 0, 'disabled': False}
                else:
                    types = _type_tuple(row)
                    kind = _kind_from_types(types)
                    attr_id = int(row[7])
                    race_id = int(row[8])
                    level = int(row[9])
                    atk = _s16(row[12], row[13])
                    df = _s16(row[14], row[15])
                    pos_id = int(row[5])
                    position = POSITION_NAMES[pos_id] if 0 <= pos_id < len(POSITION_NAMES) else 'none'
                    card = {
                        'hidden': False, 'name': None, 'kind': kind,
                        'subtype': _subtype_from_types(types, kind),
                        'attribute': ATTRIBUTE_NAMES[attr_id] if 0 <= attr_id < len(ATTRIBUTE_NAMES) else 'None',
                        'race': RACE_NAMES[race_id] if 0 <= race_id < len(RACE_NAMES) else 'None',
                        'level': level, 'atk': atk, 'def': df, 'types': types,
                        'attr_id': attr_id, 'race_id': race_id,
                        'position': position,
                        'face_down': pos_id in (2, 6, 7),
                        'overlay': bool(int(row[6])),
                        'seq': int(row[3]) - 1 if int(row[2]) in (3, 4, 5) else -1,
                        'location': LOC_BY_ID.get(int(row[2]), zname), 'row_index': pos,
                        'overlays': 0, 'counter': int(row[10]), 'disabled': bool(int(row[11])),
                        'direct_cid': ((int(row[0]) << 8) | int(row[1])),
                    }
                parsed.append((zname, card))
                pos += 1

    # resolve visible card names: exact action card id -> deck signature match -> generic label
    card_names_by_spec = {}
    for zname, card in parsed:
        if card is None or card.get('hidden'):
            continue
        name = None
        cid = card.get('direct_cid') or 0
        spec_idx = card['row_index'] + 1
        if not cid:
            cid = spec_to_cid.get(spec_idx, 0)
        if cid:
            name = db.name(cid)
        if not name:
            ex = (tuple(card['types']), card['attr_id'], card['race_id'], card['level'],
                  card['atk'], None if card['kind'] == 'link' else card['def'])
            rel = (tuple(card['types']), card['attr_id'], card['race_id'], card['level'])
            cand = exact_map.get(ex)
            if cand and len(cand) == 1:
                name = next(iter(cand))
            else:
                cand = relaxed_map.get(rel)
                if cand and len(cand) == 1:
                    name = next(iter(cand))
        card['name'] = name
        if name:
            card_names_by_spec[spec_idx] = name

    players = []
    pos = 0
    for sec in range(2):
        zones = {}
        for zname in ('deck', 'hand', 'mzone', 'szone', 'grave', 'removed', 'extra'):
            n = counts[sec * 7 + list(('deck', 'hand', 'mzone', 'szone', 'grave', 'removed', 'extra')).index(zname)]
            cards_here = []
            for _ in range(n):
                if pos < len(parsed):
                    cards_here.append(parsed[pos][1])
                pos += 1
            zones[zname] = cards_here
        zones['mzone_slots'] = _field_slots(zones['mzone'])
        zones['szone_slots'] = _field_slots(zones['szone'])
        players.append(zones)
    if actor == 0:
        your, opp, lp_you, lp_opp = players[0], players[1], lp_actor, lp_other
    else:
        your, opp, lp_you, lp_opp = players[1], players[0], lp_other, lp_actor

    options = []
    for a in raw_actions:
        name = None
        if a['spec'] > 0:
            name = card_names_by_spec.get(a['spec'])
        if not name and a['cid'] > 0 and a['cid'] <= len(cards):
            name = db.name(a['cid'])
        options.append({'index': a['index'], 'label': _action_label(a, name)})
    decision = ACTION_MSGS.get(raw_actions[0]['msg'], '') if raw_actions else ''
    return {'actor': actor, 'lp_you': lp_you, 'lp_opp': lp_opp,
            'turn': int(g[4]) if len(g) > 4 else 0, 'phase': int(g[5]) if len(g) > 5 else 0,
            'your': your, 'opp': opp, 'options': options, 'num_options': num_options,
            'decision': decision}


def _back(dr, x, y, w, h):
    dr.rounded_rectangle([x, y, x + w, y + h], radius=3, fill=(32, 52, 128), outline=(226, 200, 120), width=2)
    dr.ellipse([x + w * 0.22, y + h * 0.14, x + w * 0.78, y + h * 0.86], outline=(88, 120, 200), width=2)
    dr.ellipse([x + w * 0.36, y + h * 0.32, x + w * 0.64, y + h * 0.68], fill=(24, 40, 104), outline=(120, 150, 220), width=1)


def _position_badge(card):
    if card.get('hidden'):
        return 'SET'
    pos = card.get('position') or ''
    if pos.startswith('face-down') or pos == 'set':
        return 'SET'
    if 'defense' in pos:
        return 'DEF'
    if 'attack' in pos:
        return 'ATK'
    if pos == 'face-up':
        return 'UP'
    return ''


def _card(dr, x, y, w, h, card, small=False):
    if card.get('hidden'):
        _back(dr, x, y, w, h)
        badge = _position_badge(card)
        if badge:
            dr.rounded_rectangle([x + 2, y + 2, x + 21, y + 11], radius=2, fill=(10, 10, 18))
            dr.text((x + 11, y + 6), badge, font=font(6), fill=(255, 240, 190), anchor='mm')
        return
    kind = card.get('kind') or 'unknown'
    face, edge = FONT_KIND.get(kind, FONT_KIND['unknown'])
    dr.rounded_rectangle([x, y, x + w, y + h], radius=4, fill=face, outline=edge, width=2)
    dr.rounded_rectangle([x + 2, y + 2, x + w - 2, y + h - 2], radius=2, fill=(248, 244, 228), outline=edge, width=1)
    name = card.get('name')
    level = int(card.get('level') or 0)
    attr = card.get('attribute') or ''
    if small:
        label = (name[:6] if name else KIND_GENERIC.get(kind, '?')[:4])
        dr.rectangle([x + 2, y + 2, x + w - 2, y + 10], fill=face)
        dr.text((x + w / 2, y + h * 0.60), label, font=font(max(5, min(8, int(w / 4)))), fill=(40, 32, 20), anchor='mm')
        return
    badge = _position_badge(card)
    if badge:
        bcol = {'ATK': (190, 90, 30), 'DEF': (40, 100, 190), 'SET': (70, 70, 80), 'UP': (60, 120, 70)}.get(badge, (70, 70, 80))
        dr.rounded_rectangle([x + 2, y + 2, x + 21, y + 11], radius=2, fill=bcol)
        dr.text((x + 11, y + 6), badge, font=font(6), fill=(255, 250, 235), anchor='mm')
    if kind in ('monster', 'fusion', 'synchro', 'xyz', 'link'):
        if kind == 'xyz':
            top = f'R{level}' if level else ''
        elif kind == 'link':
            top = f'L{level}' if level else ''
        else:
            top = f'Lv{level}' if level else ''
        if top:
            dr.text((x + 25, y + 2), top, font=font(6), fill=edge)
        if attr:
            dr.text((x + w - 3, y + 2), ATTR_LETTER.get(attr, attr[:1]), font=font(7), fill=edge, anchor='ra')
    else:
        sub = (card.get('subtype') or '')[:7]
        if sub:
            dr.text((x + 25, y + 2), sub, font=font(6), fill=edge)
    disp_name = name or KIND_GENERIC.get(kind, 'Card')
    fs = max(6, int(w / 9.5))
    lines = _wrap(disp_name, max(4, int((w - 8) / (fs * 0.58))))
    max_lines = 3
    ty = y + h * 0.44 - (min(len(lines), max_lines) - 1) * (fs + 1) * 0.5
    for li, line in enumerate(lines[:max_lines]):
        dr.text((x + w / 2, ty + li * (fs + 1)), line, font=font(fs), fill=(40, 32, 20), anchor='mm')
    if kind in ('monster', 'fusion', 'synchro', 'xyz', 'link'):
        atk = card.get('atk')
        df = card.get('def')
        a = '?' if atk is None or int(atk) < 0 else str(int(atk))
        if kind == 'link':
            stat = f'{a}/-'
        else:
            d = '?' if df is None or int(df) < 0 else str(int(df))
            stat = f'{a}/{d}'
        dr.text((x + w - 3, y + h - 2), stat, font=font(max(6, int(fs * 0.9))), fill=(150, 60, 10), anchor='rs')
    ov = int(card.get('overlays') or 0)
    if ov:
        dr.text((x + 3, y + h - 2), f'*{ov}', font=font(7), fill=(30, 40, 100), anchor='ls')
    cnt = int(card.get('counter') or 0)
    if cnt:
        dr.text((x + 3, y + h - 11), f'C{cnt}', font=font(6), fill=(90, 60, 140), anchor='ls')
    if card.get('disabled'):
        dr.line([x + 3, y + h * 0.5, x + w - 3, y + h * 0.5], fill=(170, 40, 40), width=1)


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


def _pile(dr, x, y, label, count, w=96, h=64):
    dr.rounded_rectangle([x, y, x + w, y + h], radius=6, fill=(56, 72, 58), outline=(140, 158, 132), width=2)
    if count:
        _back(dr, x + 6, y + 12, 24, 34)
    txt(dr, (x + w - 8, y + 6), str(count), 16, (255, 240, 190), anchor='ra')
    txt(dr, (x + 8, y + h - 16), label, 10, (210, 225, 205))


def _option_lines(options, width=132, max_lines=3):
    lines, cur = [], 'options: '
    for o in options:
        if not o.get('label'):
            continue
        part = f"{o.get('index')}: {o.get('label')}"
        trial = cur + (' | ' if len(cur) > 9 else '') + part
        if len(trial) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = '   ' + part
            if len(lines) >= max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    return lines[:max_lines]


def render(view):
    W, H = 960, 690
    img = Image.new('RGB', (W, H), (12, 18, 38))
    dr = ImageDraw.Draw(img)
    # header
    dr.rectangle([0, 0, W, 64], fill=(14, 24, 52))
    dr.rounded_rectangle([16, 8, 380, 56], radius=10, fill=(26, 44, 88), outline=(230, 200, 110), width=2)
    txt(dr, (28, 12), 'YOU', 13, (200, 220, 255))
    lp_you = view.get('lp_you', 8000)
    txt(dr, (28, 30), f'LP {lp_you}', 20, (255, 255, 255))
    dr.rounded_rectangle([200, 36, 360, 48], radius=5, fill=(30, 30, 40), outline=(200, 210, 230))
    dr.rounded_rectangle([201, 37, 201 + int(158 * max(0, min(1, lp_you / 8000))), 47], radius=4, fill=(90, 200, 120))
    dr.rounded_rectangle([580, 8, 944, 56], radius=10, fill=(74, 30, 44), outline=(230, 200, 110), width=2)
    lp_opp = view.get('lp_opp', 8000)
    txt(dr, (932, 12), 'OPPONENT', 13, (255, 220, 220), anchor='ra')
    txt(dr, (932, 30), f'LP {lp_opp}', 20, (255, 255, 255), anchor='ra')
    dr.rounded_rectangle([600, 36, 760, 48], radius=5, fill=(30, 30, 40), outline=(200, 210, 230))
    dr.rounded_rectangle([601, 37, 601 + int(158 * max(0, min(1, lp_opp / 8000))), 47], radius=4, fill=(230, 100, 100))
    ph = PHASES.get(int(view.get('phase', -1)), f"PHASE {view.get('phase', 0)}")
    txt(dr, (480, 8), f'TURN {view.get("turn", 1)}', 20, (255, 240, 190), anchor='ma')
    txt(dr, (480, 34), ph, 13, (200, 215, 240), anchor='ma')
    # duel mat
    dr.rounded_rectangle([20, 66, 940, 456], radius=18, fill=(96, 116, 88), outline=(214, 200, 156), width=3)
    dr.rounded_rectangle([30, 74, 930, 448], radius=14, outline=(140, 160, 130), width=1)
    your = view.get('your') or {}
    opp = view.get('opp') or {}
    # zone grid: 5 columns, 4 rows (opp S/T, opp M, your M, your S/T)
    slot_w, slot_h, pitch, start_x = 86, 76, 96, 212
    cols = [start_x + i * pitch for i in range(5)]
    rows = [82, 168, 284, 370]
    for x in cols:
        for y in rows:
            _zone(dr, x, y, slot_w, slot_h)
    # piles
    _pile(dr, 34, 82, 'OPP DECK', len(opp.get('deck') or []), w=90, h=72)
    _pile(dr, 34, 168, 'OPP EXTRA', len(opp.get('extra') or []), w=90, h=72)
    _pile(dr, 34, 284, 'YOUR DECK', len(your.get('deck') or []), w=90, h=72)
    _pile(dr, 34, 370, 'YOUR EXTRA', len(your.get('extra') or []), w=90, h=72)
    _pile(dr, 836, 82, 'OPP GRAVE', len(opp.get('grave') or []), w=90, h=72)
    _pile(dr, 836, 168, 'OPP BANISH', len(opp.get('removed') or []), w=90, h=72)
    _pile(dr, 836, 284, 'YOUR GRAVE', len(your.get('grave') or []), w=90, h=72)
    _pile(dr, 836, 370, 'YOUR BANISH', len(your.get('removed') or []), w=90, h=72)
    # center decision info between the battle rows
    decision = view.get('decision') or ''
    txt(dr, (480, 250), f'DECISION: {decision or "-"}   ·   LEGAL OPTIONS: {view.get("num_options", 0)}',
        12, (255, 245, 200), anchor='ma')
    txt(dr, (480, 266), f'last move: {str(view.get("last_action") or "-")[:62]}', 11, (225, 235, 220), anchor='ma')
    # field cards by exact zone sequence
    def place(slots, row_y):
        for i in range(5):
            card = slots[i] if slots and i < len(slots) else None
            if card is None:
                continue
            _card(dr, cols[i] + 3, row_y + 2, slot_w - 6, slot_h - 4, card)
    place(opp.get('szone_slots'), 82)
    place(opp.get('mzone_slots'), 168)
    place(your.get('mzone_slots'), 284)
    place(your.get('szone_slots'), 370)
    # opponent hand backs (hidden cards)
    opp_hand = opp.get('hand') or []
    txt(dr, (28, 468), f'OPPONENT HAND {len(opp_hand)}', 11, (205, 215, 235))
    for i in range(min(len(opp_hand), 14)):
        _back(dr, 200 + i * 21, 460, 17, 24)
    # your hand (visible to the owner; hidden opponent cards are never in this list)
    hand = your.get('hand') or []
    txt(dr, (28, 508), f'YOUR HAND {len(hand)}', 11, (205, 215, 235))
    for i, card in enumerate(hand[:14]):
        _card(dr, 200 + i * 44, 494, 40, 52, card, small=True)
    # options preview (decoded option indices + labels, wrapped)
    for li, line in enumerate(_option_lines(view.get('options') or [])):
        txt(dr, (20, 558 + li * 17), line, 10, (180, 200, 225))
    if view.get('ended'):
        win = bool(view.get('success'))
        col = (40, 140, 80) if win else (170, 50, 60)
        dr.rounded_rectangle([300, 200, 660, 310], radius=26, fill=col, outline=(255, 240, 190), width=4)
        txt(dr, (480, 255), 'YOU WIN!' if win else 'YOU LOSE', 46, (255, 255, 255), anchor='mm')
    dr.rectangle([0, H - 24, W, H], fill=(8, 12, 26))
    txt(dr, (8, H - 20), view.get('caption', 'YGOEnv'), 11, (185, 195, 215))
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
        self._step_reward = 0.0
        self.duel_winner = None
        self.duel_native_done = False
        self.duel_native_truncated = False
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
        self.duel_native_truncated = False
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
                'legal_actions': [] if self.ended else list(range(self._num_options())),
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
            done = bool(_idx(terminated))
            self.duel_native_truncated = bool(_idx(truncated)) and not done
        else:
            obs, rewards, done, info = res
            done = bool(_idx(done))
        self.obs, self.info = obs, info
        reward = float(_idx(rewards))
        self.duel_reward += reward
        self._step_reward += reward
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
        while not self.duel_native_done and not self.duel_native_truncated and self._to_play() != 0:
            guard += 1
            if guard > 10000:
                raise RuntimeError('YGOEnv opponent did not yield the turn')
            self._env_step(self._model_action())

    def is_legal_action(self, action):
        return not self.ended and self._to_play() == 0 and 0 <= int(action) < self._num_options()

    def step(self, action):
        if self.ended:
            raise ValueError('episode closed')
        try:
            index = int(action)
        except (TypeError, ValueError):
            raise ValueError('action must be a legal option index')
        if not self.is_legal_action(action):
            raise ValueError('action outside the legal options')
        self._step_reward = 0.0
        self._last_action = action
        labels = self._option_labels()
        self._last_label = labels.get(index, 'Option %d' % index)
        self._env_step(index)
        self.steps += 1
        self.duel_steps += 1
        if not self.duel_native_done and self.play_mode == 'self':
            self._advance_opponent()
        duel_truncated = self.duel_native_truncated or (
            not self.duel_native_done and self.duel_steps >= self.phase_max_steps)
        if self.duel_native_done or duel_truncated:
            won = int(self.duel_native_done and self.duel_winner == 0)
            self.duel_results.append({'won': won, 'terminated': int(self.duel_native_done),
                                      'steps': self.duel_steps})
            if self.duel_index + 1 < self.duels_total:
                self._start_duel(self.duel_index + 1)
                return self._transition(False, False)
            self.ended = True
            self.native_done = bool(self.duel_native_done)
            self.truncated = duel_truncated
            self.winner = self.duel_winner
            self.final_reward = self.duel_final_reward
            self.win_reason = self.duel_win_reason
            return self._transition(bool(self.duel_native_done), duel_truncated)
        return self._transition(False, False)

    def _transition(self, terminated, truncated):
        # Include automatic opponent actions, even when the opponent ends a duel.
        self.total_reward += self._step_reward
        return Transition(self._step_reward, terminated, truncated)


    def _db(self):
        if getattr(self, '_carddb', None) is None:
            self._carddb = CardDB(os.environ.get('YGO_DIR', '/srv/ygo-agent'))
        return self._carddb

    def _deck_names(self):
        try:
            name = None
            if 0 <= getattr(self, 'duel_index', -1) < len(getattr(self, 'duel_decks', [])):
                name = self.duel_decks[self.duel_index]
            return [name, getattr(self, 'opponent_deck', None)]
        except Exception:
            return []

    def _option_labels(self):
        labels = {}
        try:
            view = decode(self.obs, self.info, self._db(), self._deck_names())
            for option in view.get('options') or []:
                labels[int(option['index'])] = option['label']
        except Exception:
            pass
        return labels

    def frame(self):
        """Live audit-video frame: YGO duel field decoded from the live structured observation."""
        view = decode(self.obs, self.info, self._db(), self._deck_names())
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
        return state_hash({'adapter': 'ygoenv', 'family': self.instance['family'],
                           'seed': int(self.instance['seed']),
                           'duel_seeds': list(self.duel_seeds),
                           'duel_decks': list(self.duel_decks),
                           'steps': self.steps, 'to_play': self._to_play(),
                           'num_options': self._num_options(),
                           'obs': self.observe(), 'terminated': self.duel_native_done,
                           'winner': self.duel_winner})

    def close(self):
        try:
            self.env.close()
        except Exception:
            pass
