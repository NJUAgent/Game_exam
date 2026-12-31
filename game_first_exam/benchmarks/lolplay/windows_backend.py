"""Windows-only trusted desktop. Never accept executable code or shell commands."""
import base64
import ctypes
from ctypes import wintypes
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import sys

from instance_schema import COMMIT, HOST_HASHES

TITLE = 'League of Legends (TM) Client'
KEYS = set('qwerdfasbpychgzxv1234567') | {'space', 'tab'}
KINDS = {'MOVE_TO', 'CLICK', 'RIGHT_CLICK', 'DOUBLE_CLICK', 'PRESS', 'HOTKEY',
         'WAIT', 'DONE', 'FAIL'}


def verify(root):
    for name, expected in HOST_HASHES.items():
        if hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() != expected:
            raise RuntimeError('Windows backend file mismatch: ' + name)
    manifest = json.loads(Path(__file__).with_name('SOURCE.json').read_text())
    if manifest['commit'] != COMMIT:
        raise RuntimeError('wrong native source')
    for name, sha in manifest['runtime_sha256'].items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != sha:
            raise RuntimeError('native source mismatch: ' + name)
    for package in ('task', 'desktop_env', 'lolworld_env'):
        for path in (root / package).rglob('*'):
            if path.is_file() and path.relative_to(root).as_posix() not in manifest['runtime_sha256']:
                raise RuntimeError('use a clean runtime-only extraction without bytecode')


def converter(root):
    spec = importlib.util.spec_from_file_location(
        '_lolplay_computer', root / 'agents/prompt_agent/computer_13.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def preflight(root):
    if sys.platform != 'win32':
        raise RuntimeError('native LOLPlay requires an interactive Windows desktop')
    verify(root)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(root.resolve()))
    from desktop_env import DesktopEnv
    from lolworld_env import LoLWorldClient
    desktop = DesktopEnv()
    client = LoLWorldClient()
    if client.phase() != 'None' or desktop.game_process_ids():
        raise RuntimeError('client must be idle without an existing game')
    return desktop, client


def validate_action(computer, value, size):
    try:
        kind, p = computer.action_parts(value)
    except (OverflowError, TypeError, ValueError):
        raise ValueError('malformed computer_13 input') from None
    if kind not in KINDS or p.get('duration', 0) > 1:
        raise ValueError('unsupported input or duration')
    if kind == 'PRESS' and p['key'] not in KEYS:
        raise ValueError('unsupported game key')
    if kind == 'HOTKEY' and p['keys'] not in [['ctrl', k] for k in 'qwer']:
        raise ValueError('unsupported chord')
    if kind in {'MOVE_TO', 'CLICK', 'RIGHT_CLICK', 'DOUBLE_CLICK'}:
        if any(type(p.get(k)) is not int or not 0 <= p[k] < n for k, n in zip('xy', size)):
            raise ValueError('requires absolute in-game pixels')
    return kind


class NativeTaskSession:
    def __init__(self, root, task_id):
        self.desktop, self.client = preflight(root)
        self.computer = converter(root)
        module = importlib.import_module(f'task.task_{task_id:03}')
        self.task = getattr(module, f'Task{task_id:03}')()
        self.owned = False

    def setup(self):
        if self.owned or self.client.phase() != 'None' or self.desktop.game_process_ids():
            raise RuntimeError('an idle League client is required')
        self.owned = True
        self.task.setup(timeout=600)

    def bind(self):
        self.desktop.bind_window(TITLE)
        windows = self.desktop.game_windows(TITLE)
        if (len(windows) != 1 or windows[0]['hwnd'] != self.desktop.hwnd
                or windows[0]['pid'] not in self.desktop.game_process_ids()):
            raise RuntimeError('wrong game process')
        self.screen()
        self.desktop.center_mouse()

    def screen(self):
        self.desktop._check_foreground()
        user = ctypes.windll.user32
        rect, origin = wintypes.RECT(), wintypes.POINT()
        hwnd = ctypes.c_void_p(self.desktop.hwnd)
        if not hwnd.value or not user.GetClientRect(hwnd, ctypes.byref(rect)) or not user.ClientToScreen(
                hwnd, ctypes.byref(origin)):
            raise RuntimeError('missing game window')
        width, height = self.desktop.gui.size()
        if (origin.x, origin.y, rect.right, rect.bottom) != (0, 0, width, height):
            raise RuntimeError('game must cover the primary screen')
        return width, height

    def capture(self, action=None):
        size = self.screen()
        if action is None:
            obs = self.desktop.get_obs()
        else:
            # Only the pinned converter can generate DesktopEnv instructions.
            code = self.computer.action_to_code(action)
            obs, _, _, _ = self.desktop.step(code, sleep_after_execution=0)
        if self.screen() != size:
            raise RuntimeError('display changed during capture')
        png = obs['screenshot']
        if tuple(int.from_bytes(png[i:i+4], 'big') for i in (16, 20)) != size:
            raise RuntimeError('capture dimensions do not match client area')
        return base64.b64encode(png).decode('ascii')

    def close(self):
        if self.owned:
            from lolworld_env import exit_custom_game
            self.owned = False
            def leave():
                if not self.desktop.hwnd:
                    self.desktop.bind_window(TITLE)
                self.screen()
                self.desktop.exit_game()
            exit_custom_game(self.client, leave_game=leave)
