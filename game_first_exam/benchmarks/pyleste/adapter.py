"""Thin Pyleste adapter: PICO-8 Celeste Classic emulator, one frozen room-clear exam.

Upstream: CelesteClassic/Pyleste at the pinned commit (unmodified). The adapter
freezes the room (a native level id or a custom 16x16 map), the spawn point and
a frame budget. The agent sees the room map, the live objects and the character
state as JSON and submits combined PICO-8 button states; one action is one 1/30 s
native frame. Leaving the room through the top edge ends the episode as success;
the character dying (spikes or the pit) ends it as a failure; the frame budget
is an exam step limit. The cart would otherwise advance to the next room
or respawn the player. Neither event terminates the native emulator.

The engine is deterministic: the same setup and inputs give the same state, so
the pinned initial_state_sha256 is a real calibrated digest, not a placeholder.

The emulator has no pixel renderer (its _draw only calls empty object draw
methods). For the audit video only, the adapter renders the native PICO-8 screen
itself: the public Celeste Classic cart's sprite sheet (fetched at image build,
sha256 pinned) plus the original cart's Lua _draw sequence (map layers 4/2/8,
object sprites, player hair palette). It is an audit frame, not an observation
(capabilities.images stays false, the observation stays the JSON map-state).
"""
import importlib.metadata
import os
import sys
from pathlib import Path

from contracts import Capabilities, Transition
from encoding import state_hash

# The 15 combined PICO-8 button states used by the upstream search examples
# (l=1, r=2, u=4, d=8, z=jump=16, x=dash=32).
ALIASES = {
    'none': 0, 'left': 1, 'right': 2,
    'jump': 16, 'jump_left': 17, 'jump_right': 18,
    'dash': 32, 'dash_left': 33, 'dash_right': 34,
    'dash_up': 36, 'dash_up_left': 37, 'dash_up_right': 38,
    'dash_down': 40, 'dash_down_left': 41, 'dash_down_right': 42,
}

# The shared client accepts strings. Decimal masks expose all native inputs.
ACTIONS = {str(mask): mask for mask in range(64)} | ALIASES

PALETTE = [
    (0, 0, 0), (29, 43, 83), (126, 37, 83), (0, 135, 81),
    (171, 82, 54), (95, 87, 87), (194, 195, 199), (255, 241, 232),
    (255, 0, 77), (255, 163, 0), (255, 236, 39), (0, 228, 54),
    (41, 173, 255), (131, 118, 156), (255, 119, 168), (255, 204, 170),
]


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        for name, version in instance['engine_versions'].items():
            if importlib.metadata.version(name) != version:
                raise ValueError('pyleste dependency version mismatch: ' + name)
        directory = os.environ.get('PYLESTE_DIR', '/srv/pyleste')
        if directory not in sys.path:
            sys.path.insert(0, directory)
        from PICO8 import PICO8
        from Carts.Celeste import Celeste
        import CelesteUtils as utils

        commit_file = Path(os.environ.get(
            'PYLESTE_COMMIT_FILE', str(Path(assets or '/srv') / 'pyleste_commit.txt')))
        if not commit_file.is_file() or commit_file.read_text().strip() != instance['engine_commit']:
            raise ValueError('pyleste source commit pin mismatch; start with the pinned simulator source')
        self._assets = Path(assets) if assets else Path('/srv')
        self.p8 = PICO8(Celeste)
        level = instance['level_id']
        if instance['custom_map']:
            utils.replace_room(self.p8, level, instance['custom_map'])
        utils.load_room(self.p8, level)
        utils.skip_player_spawn(self.p8)
        self.frames = 0
        self.max_frames = instance['max_steps']
        self.outcome = None
        # audit-video renderer state (never part of the fingerprint)
        self._gfx = None
        self._flags = None
        self._hair = None
        self._spr_off = 0.0
        self._last_mask = 0
        player = self.p8.game.get_player()
        if player is not None and type(player).__name__ == 'player':
            self._advance_hair(player)

    def spec(self):
        return {'adapter_version': '1.0.0',
                'capabilities': Capabilities(images=False, action_mode='enum', native_truncation=False).to_dict(),
                'action_schema': {'type': 'string', 'enum': list(ACTIONS)},
                'observation': 'Decoded room map (16x16 semantic characters), objects and character state as JSON '
                               '(map-state-v2).'}

    def _tiles(self):
        g = self.p8.game
        return [[int(self.p8.mget(g.room.x * 16 + tx, g.room.y * 16 + ty)) for tx in range(16)]
                for ty in range(16)]

    _MAP_SYMBOLS = {17: '^', 27: 'v', 43: '>', 59: '<', 18: 's', 22: 'b', 23: 'c', 1: 'p',
                    11: '=', 12: '=', 26: '*', 28: 'F', 64: 'f', 8: 'k', 20: 'C'}

    def _map_symbols(self):
        """The agent-visible room map: semantic characters decoded from the native tile ids,
        so the agent never has to know PICO-8 tile numbers or flag bits."""
        g = self.p8.game
        rows = []
        for ty in range(16):
            row = []
            for tx in range(16):
                tile = int(self.p8.mget(g.room.x * 16 + tx, g.room.y * 16 + ty))
                if tile == 0:
                    row.append('.')
                elif self.p8.fget(tile, 0):
                    row.append('~' if self.p8.fget(tile, 4) else '#')
                else:
                    row.append(self._MAP_SYMBOLS.get(tile, '?'))
            rows.append(''.join(row))
        return rows

    # Explicit native field selection. Include timers even before the cart lazily
    # creates them, so a newly spawned spring and a spent spring are unambiguous.
    _OBJECT_FIELDS = {
        'player_spawn': ('state', 'target', 'delay'),
        'balloon': ('timer',),
        'spring': ('delay', 'hide_in', 'hide_for'),
        'fall_floor': ('state', 'delay'),
        'platform': ('dir', 'last'),
        'chest': ('timer',),
        'fruit': ('start', 'off'),
        'fly_fruit': ('fly', 'step'),
    }

    def _objects(self):
        result = []
        for obj in self.p8.game.objects:
            if obj is None or type(obj).__name__ == 'player':
                continue
            kind = type(obj).__name__
            h = obj.hitbox
            entry = {'type': kind, 'x': obj.x, 'y': obj.y, 'sprite': obj.spr,
                     'hitbox': [h.x, h.y, h.w, h.h], 'collidable': bool(obj.collideable),
                     'spd_x': obj.spd.x, 'spd_y': obj.spd.y,
                     'rem_x': obj.rem.x, 'rem_y': obj.rem.y}
            for field in self._OBJECT_FIELDS.get(kind, ()):
                entry[field] = getattr(obj, field, 0)
            result.append(entry)
        return result

    def _player(self):
        p = self.p8.game.get_player()
        if p is None or type(p).__name__ != 'player':
            return None
        return {'x': p.x, 'y': p.y, 'rem_x': p.rem.x, 'rem_y': p.rem.y,
                'spd_x': p.spd.x, 'spd_y': p.spd.y, 'grace': p.grace,
                'p_jump': p.p_jump, 'p_dash': p.p_dash, 'jbuffer': p.jbuffer,
                'facing_left': p.flip.x, 'on_ground': bool(p.is_solid(0, 1)),
                'djump': p.djump, 'dash_time': p.dash_time, 'dash_effect_time': p.dash_effect_time,
                'dash_target_x': p.dash_target.x, 'dash_target_y': p.dash_target.y,
                'dash_accel_x': p.dash_accel.x, 'dash_accel_y': p.dash_accel.y}

    def observe(self):
        g = self.p8.game
        return {'level_id': g.level_index(), 'outcome': self.outcome,
                'freeze': g.freeze, 'delay_restart': g.delay_restart,
                'max_djump': g.max_djump, 'has_dashed': g.has_dashed, 'has_key': g.has_key,
                'map': self._map_symbols(), 'objects': self._objects(), 'player': self._player()}

    def step(self, action):
        if self.outcome is not None or self.frames >= self.max_frames:
            raise ValueError('episode closed')
        if not isinstance(action, str) or action not in ACTIONS:
            raise ValueError('unknown Pyleste button mask or alias')
        self._last_mask = ACTIONS[action]
        self.p8.set_btn_state(self._last_mask)
        self.p8.step()
        self.frames += 1
        game = self.p8.game
        level = game.level_index()
        start = self.instance['level_id']
        if level not in (start, start + 1):
            raise RuntimeError('unexpected Pyleste room transition')
        # The cart schedules a restart on death. A spawn in the same room
        # cannot establish an exit. A simultaneous death takes priority.
        if game.delay_restart > 0:
            self.outcome = 'dead'
        elif level == start + 1:
            self.outcome = 'exited'
        player = game.get_player()
        if type(player).__name__ == 'player':
            self._spr_off += 0.25
            self._advance_hair(player)
        # Pyleste has no native done flag. The common server checks the
        # one-room stop policy first, then the public max_steps budget.
        return Transition(float(self.success()), policy_stop=self.outcome is not None)

    def success(self):
        return self.outcome == 'exited'

    def metrics(self):
        success = int(self.success())
        player = self._player()
        return {'success': success, 'completion_score': 100 * success,
                'native_frames': self.frames, 'exam_frame_limit': self.max_frames,
                'room_source': 'custom' if self.instance['custom_map'] else 'native',
                'start_level_id': self.instance['level_id'],
                'final_level_id': self.p8.game.level_index(),
                'delay_restart': self.p8.game.delay_restart, 'outcome': self.outcome,
                'exit_frames': self.frames if success else None,
                'final_x': None if player is None else player['x'],
                'final_y': None if player is None else player['y']}

    def fingerprint(self):
        return state_hash({'adapter': 'pyleste', 'tiles': self._tiles(),
                           'state': self.observe(), 'frames': self.frames})

    def _advance_hair(self, player):
        # Rendering can be requested repeatedly without advancing animation.
        if self._hair is None:
            self._hair = [[player.x, player.y, max(1, min(2, 3 - i))] for i in range(5)]
        facing = -1 if player.flip.x else 1
        last = [player.x + 4 - facing * 2, player.y + (4 if self._last_mask & 8 else 3)]
        for h in self._hair:
            h[0] += (last[0] - h[0]) / 1.5
            h[1] += (last[1] + 0.5 - h[1]) / 1.5
            last = h

    # --- audit video: the native PICO-8 Celeste screen -------------------------------

    def _cart_file(self):
        for candidate in [os.environ.get('PYLESTE_CART'),
                          self._assets / 'celeste.p8.png', Path('/srv/celeste.p8.png')]:
            if candidate and Path(candidate).is_file():
                return Path(candidate)
        return None

    def _load_cart(self):
        if self._gfx is not None:
            return True
        path = self._cart_file()
        if path is None:
            return False
        from PIL import Image
        im = Image.open(path).convert('RGBA')
        px = list(im.getdata())
        rom = bytes(((p[3] & 3) << 6) | ((p[0] & 3) << 4) | ((p[1] & 3) << 2) | (p[2] & 3)
                    for p in px[:32768])
        self._gfx = rom[:0x2000]
        self._flags = rom[0x3000:0x3100]
        return True

    @staticmethod
    def _spr_pixel(gfx, spr, x, y):
        sx = (spr % 16) * 8 + x
        sy = (spr // 16) * 8 + y
        b = gfx[(sy * 128 + sx) >> 1]
        return (b & 0x0f) if (sx & 1) == 0 else (b >> 4)

    def _spr(self, P, s, x, y, flip_x=False, flip_y=False, over=0):
        if s is None or int(s) <= 0:
            return
        s = int(s)
        x = int(x)
        y = int(y)
        gfx = self._gfx
        for dy in range(8):
            py = 7 - dy if flip_y else dy
            for dx in range(8):
                px = 7 - dx if flip_x else dx
                c = self._spr_pixel(gfx, s, px, py)
                if c != 0:
                    xx = x + dx
                    yy = y + dy
                    if 0 <= xx < 128 and 0 <= yy < 128:
                        if c == 8 and over:
                            c = over
                        P[yy, xx] = PALETTE[c & 15]

    def _map_layer(self, P, rx, ry, layers):
        for ty in range(16):
            for tx in range(16):
                tid = int(self.p8.mget(rx * 16 + tx, ry * 16 + ty))
                if tid and (self._flags[tid] & layers):
                    self._spr(P, tid, tx * 8, ty * 8)

    @staticmethod
    def _circfill(P, cx, cy, r, col):
        r = int(max(0, r))
        c = PALETTE[col & 15]
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r + r:
                    x = int(round(cx)) + dx
                    y = int(round(cy)) + dy
                    if 0 <= x < 128 and 0 <= y < 128:
                        P[y, x] = c

    def _player_spr(self, g, p, mask):
        on_ground = p.is_solid(0, 1)
        h_input = 1 if (mask & 2) else (-1 if (mask & 1) else 0)
        if not on_ground:
            if p.is_solid(h_input, 0):
                return 5
            return 3
        if mask & 8:
            return 6
        if mask & 4:
            return 7
        if p.spd.x == 0 or not (mask & 1) and not (mask & 2):
            return 1
        return 1 + int(self._spr_off % 4)

    def _screen(self):
        # mirrors the original cart's Lua _draw() sequence
        import numpy as np
        P = np.zeros((128, 128, 3), dtype=np.uint8)
        g = self.p8.game
        rx, ry = int(g.room.x), int(g.room.y)
        self._map_layer(P, rx, ry, 4)                       # background terrain
        for o in g.objects:                                 # platforms / big chest
            if o is None:
                continue
            n = type(o).__name__
            if n == 'platform':
                self._spr(P, 11, o.x, o.y - 1)
                self._spr(P, 12, o.x + 8, o.y - 1)
            elif n == 'big_chest':
                self._spr(P, 96, o.x, o.y)
                self._spr(P, 97, o.x + 8, o.y)
        self._map_layer(P, rx, ry, 2)                       # terrain
        for o in g.objects:
            if o is None:
                continue
            n = type(o).__name__
            if n == 'platform':
                continue
            if n == 'player':
                col = 8 if o.djump == 1 else (7 + int((g.frames / 3) % 2) * 4 if o.djump == 2 else 12)
                for x, y, radius in self._hair:
                    self._circfill(P, x, y, radius, col)
                self._spr(P, self._player_spr(g, o, self._last_mask), o.x, o.y,
                          flip_x=o.flip.x, over=col)
            elif n == 'player_spawn':
                self._spr(P, 3, o.x, o.y)
            elif n == 'balloon':
                if o.spr == 22:
                    self._spr(P, 13, o.x, o.y + 6)
                    self._spr(P, o.spr, o.x, o.y)
            elif n == 'fall_floor':
                if o.state != 2:
                    if o.state != 1:
                        self._spr(P, 23, o.x, o.y)
                    else:
                        self._spr(P, 23 + (15 - o.delay) // 5, o.x, o.y)
            elif n == 'fake_wall':
                self._spr(P, 64, o.x, o.y)
                self._spr(P, 65, o.x + 8, o.y)
                self._spr(P, 80, o.x, o.y + 8)
                self._spr(P, 81, o.x + 8, o.y + 8)
            else:
                if getattr(o, 'spr', None) is not None and o.spr > 0:
                    self._spr(P, o.spr, o.x, o.y,
                              flip_x=getattr(o.flip, 'x', False), flip_y=getattr(o.flip, 'y', False))
        self._map_layer(P, rx, ry, 8)                       # foreground terrain
        return P

    def frame(self):
        """The live native screen as an HxWx3 uint8 RGB audit frame (or None without the cart)."""
        if not self._load_cart():
            return None
        return self._screen()

    def close(self):
        pass
