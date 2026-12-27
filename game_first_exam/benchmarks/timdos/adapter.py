"""The Incredible Machine (MS-DOS games in js-dos) behind the Game Exam adapter contract."""
import base64
import http.server
import io
import socketserver
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image
from contracts import Capabilities, Transition
from encoding import state_hash
from playwright.sync_api import sync_playwright

GAMES = {
    "incredible-machine": {"url":"https://cdn.dos.zone/custom/dos/incredible-machine.jsdos"},
}
JSDOS = ("js-dos.js", "js-dos.css", "emulators/emulators.js",
         "emulators/wdosbox.js", "emulators/wdosbox.wasm",
         "emulators/wdosbox-x.js", "emulators/wdosbox-x.wasm",
         "emulators/wlibzip.js", "emulators/wlibzip.wasm")
JSDOS_BASE = "https://unpkg.com/js-dos@8.3.14/dist/"
_VENDOR = None
_BUNDLE = None
# Every accepted chord is split into keys that the bundled browser can dispatch.
# Unsupported names fail the public grammar before the simulator is advanced.
_KEY_NAMES = (
    "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Control", "Alt", "Shift", "Meta",
    "Enter", "Escape", "Tab", "Backspace", "Space", "Delete", "Insert", "Home", "End",
    "PageUp", "PageDown", "CapsLock", "NumLock", "ScrollLock", "Pause", "PrintScreen",
    "NumpadAdd", "NumpadSubtract", "NumpadMultiply", "NumpadDivide", "NumpadDecimal",
    "NumpadEnter", "Minus", "Equal", "Comma", "Period", "Slash", "Semicolon", "Quote",
    "BracketLeft", "BracketRight", "Backslash", "Backquote",
    *(f"F{i}" for i in range(1, 13)),
    *(f"Numpad{i}" for i in range(10)),
)
_KEY_MAP = {name.lower(): name for name in _KEY_NAMES}
_KEY_MAP.update({
    "up": "ArrowUp", "down": "ArrowDown", "left": "ArrowLeft", "right": "ArrowRight",
    "ctrl": "Control", "esc": "Escape", "return": "Enter", "spacebar": "Space",
    "pgup": "PageUp", "pgdn": "PageDown", "del": "Delete", "ins": "Insert",
})
_KEY_PATTERN = r"(?ai:(?:[a-z0-9]|key[a-z]|digit[0-9]|" + "|".join(_KEY_MAP) + "))"
_CHORD = _KEY_PATTERN + r"(?:\+" + _KEY_PATTERN + r")*"
_DURATION = r"[0-9]{1,3}(?:\.[0-9]+)?"
ACTION_PATTERN = (r"^(click( (left|right|shift|ctrl|alt)(\+(shift|ctrl|alt))*)?"
                  r"|move [0-9]{1,3},[0-9]{1,3}|drag [0-9]{1,3},[0-9]{1,3}"
                  r"|scroll_(up|down) [0-9]{1,4}|write [\x20-\x7e]{1,64}"
                  r"|press_key " + _CHORD + r"|hold_key " + _CHORD + r"(?:," + _DURATION + r")?"
                  r"|wait " + _DURATION + r")$")
PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="vendor/js-dos/js-dos.css">
<script src="vendor/js-dos/js-dos.js"></script></head>
<body style="margin:0;background:#000"><div id="dos" style="width:640px;height:400px"></div>
<script>window.__dos = Dos(document.getElementById("dos"), {url: "game.jsdos", autoStart: true,
  renderBackend: "canvas", kiosk: true, mouseCapture: false,
  onEvent: (key) => { if(key === "ci-ready") window.gameReady = true; },
  pathPrefix: "vendor/js-dos/emulators/"});</script></body></html>"""
WINDOW = 0.4


def _colors(frame):
    r,g,b = frame.transpose(2,0,1)
    return (r>140)&(g<80)&(b<80), (r>155)&(g>155)&(b<100), (r<50)&(g>115)&(b>115)


def at_menu(game, frame):
    red, yellow, teal = _colors(frame)
    return yellow[70:300,35:255].sum() > 13000 and teal[65:200,280:530].sum() > 24000


def puzzle_events(frame):
    # The first conveyor carries the lower blue ball off its original platform.
    # Restrict to the full-size workshop. The preview also contains small copies.
    _, yellow, teal = _colors(frame)
    r,g,b = frame.transpose(2,0,1)
    blue = (r<75)&(g<75)&(b>100)
    workshop = teal[10:190,15:240].sum() > 28500
    moved = (workshop and blue[223:258,79:113].sum()<120
             and blue[215:293,155:492].sum()>310)
    # Puzzle completion is a native modal with a central panel and four gold rows.
    complete = (workshop and teal[110:208,185:388].sum() < 400 and
                all(yellow[y:y+10,188:387].sum()>560 for y in (116,144,177,196)))
    return bool(moved or complete), bool(complete)


# The two-level route is graded on the same 640 x 400 RGB observations as
# the player. Only the long puzzle variant uses this classifier.
def mirror_event(frame):
    """Read the first completion, second workshop, baskets and final title."""
    red, gold, teal = _colors(frame)
    panel = (teal[110:208,185:388].sum() < 400 and
             all(gold[y:y+10,188:387].sum() > 560 for y in (116, 144, 177, 196)))
    # The first header digit has a vertical stroke. The second has a
    # right-hand arc and a wide foot. Require the matching workshop too.
    glyph = frame[119:125,270:277].max(axis=2) < 130
    one = glyph[:,2].sum() >= 5 and glyph[:,4:6].sum() <= 3
    two = (glyph[:,2].sum() <= 4 and glyph[:,4:6].sum() >= 6
           and glyph[5,1:6].sum() >= 4)
    if panel and one and red[300:314,82:560].sum() > 1800 and puzzle_events(frame)[1]:
        return "complete-1"

    # Full-size Mirror Images has two red brick enclosures and two U-shaped
    # gray baskets. Neither the control-panel preview nor Puzzle 1 has these.
    if any(red[43:144,x:x+80].sum() < 1050 for x in (48, 448)):
        return None
    r, g, b = frame.transpose(2, 0, 1)
    lum = r.astype(np.int16)
    metal = (r > 95) & (np.abs(lum - b) < 20) & (np.abs(lum - g) < 20)
    if (any(metal[270:284,x:x+87].sum() < 450 for x in (140, 350)) or
            any(metal[200:266,x:x+14].sum() < 230 for x in (128, 226, 336, 434))):
        return None
    blue = (r < 75) & (g < 75) & (b > 100)
    filled = all(blue[230:270,x:x+78].sum() > 250 for x in (146, 353))
    if filled:
        return "complete-2" if panel and two else "both-balls"
    if not panel and all(blue[151:187,x:x+39].sum() > 250 for x in (46, 494)):
        return "workshop-2"
    return None


def mirror_progress(position, event):
    """Keep partial credit. A final frame can also prove both baskets are full."""
    if position == 0 and event == "complete-1":
        return 1
    if position == 1 and event == "workshop-2":
        return 2
    if position == 2 and event == "both-balls":
        return 3
    if position in (2, 3) and event == "complete-2":
        return 4
    return position


def _bundle(game, url):
    global _BUNDLE
    if _BUNDLE is None:
        _BUNDLE = Path(tempfile.mkdtemp(prefix="vgb-bundles-"))
    path = _BUNDLE / f"{game}.jsdos"
    if not path.exists():
        with urllib.request.urlopen(url, timeout=300) as r:
            path.write_bytes(r.read())
    return path


def _jsdos(name):
    global _VENDOR
    if _VENDOR is None:
        _VENDOR = Path(tempfile.mkdtemp(prefix="vgb-jsdos-"))
    path = _VENDOR / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(JSDOS_BASE + name, timeout=60) as r:
            path.write_bytes(r.read())
    return path.read_bytes()


def _key(name):
    if len(name) == 1 and name.isascii() and name.isalnum():
        return name
    token = name.lower()
    if token.startswith("key") and len(token) == 4 and "a" <= token[3] <= "z":
        return token[3]
    if token.startswith("digit") and len(token) == 6 and "0" <= token[5] <= "9":
        return token[5]
    return _KEY_MAP[token]


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        self.game = GAMES[instance["game_id"]]
        self.steps = 0
        self.checkpoint = 0
        self.won = False
        self.dir = Path(assets or ".")
        self.total = self.instance["checkpoints"]
        self.server = self._serve(assets)
        self.env = None
        self.driver = sync_playwright().start()
        self.browser = self.driver.chromium.launch(
            headless=True, args=["--disable-web-security", "--autoplay-policy=no-user-gesture-required",
                                 "--mute-audio", "--no-sandbox", "--disable-dev-shm-usage"])
        self.page = self.browser.new_page(viewport={"width": 640, "height": 400})
        self.env = self.browser
        self.page.goto(f"http://127.0.0.1:{self.server.server_address[1]}/index.html",
                       wait_until="domcontentloaded", timeout=60000)
        self._wait_canvas()
        self.pointer = (320, 200)
        self.page.wait_for_function("() => window.gameReady === true", timeout=90000)
        self.page.mouse.click(*self.pointer)
        game = instance["game_id"]
        if game == "incredible-machine":
            time.sleep(5)
            self.page.keyboard.press("1", delay=100)
        else:
            time.sleep(7)
        for _ in range(28):
            time.sleep(1.8)
            self.obs = self._shot()
            if at_menu(game, self.frame()):
                self._paused(True)
                self.obs = self._shot()
                if at_menu(game, self.frame()):
                    break
                self._paused(False)
            self.page.keyboard.press("Enter",delay=90)
        else:
            self.close()
            raise RuntimeError("The game failed to reach the playable menu")

        if game == "incredible-machine":
            # Open the full-size board before the first observation. The first click
            # sometimes just brings the DOS mouse into focus.
            self._paused(False)
            self.pointer = self._point("65,96")
            self.page.mouse.move(*self.pointer)
            time.sleep(0.45)
            for _ in range(4):
                self.page.mouse.click(*self.pointer,delay=130)
                time.sleep(1.1)
                self.obs = self._shot()
                _, _, teal = _colors(self.frame())
                if teal[10:190,15:240].sum()>35500:
                    self._paused(True)
                    self.obs = self._shot()
                    break
            else:
                self.close()
                raise RuntimeError("The first puzzle did not open")

    def spec(self):
        return {"adapter_version": "1.0.0",
                "capabilities": Capabilities(images=True, action_mode="text", native_truncation=False).to_dict(),
                "action_schema": {"type": "string", "pattern": ACTION_PATTERN, "max_length": 80},
                "observation": "native 640x400 RGB frame of the running DOS game, PNG transport only",
                "actions": "one keyboard/mouse action per step; the game is paused while the agent thinks"}

    def observe(self):
        return {"image_png_base64": self._png()}

    def step(self, action):
        before = self.checkpoint
        self._paused(False)
        try:
            self._act(action)
            time.sleep(WINDOW)
        finally:
            self._paused(True)
        self.steps += 1
        self.obs = self._shot()
        frame = self.frame()
        if self.total == 4:
            self.checkpoint = mirror_progress(self.checkpoint, mirror_event(frame))
        else:
            moved, complete = puzzle_events(frame)
            if complete:
                self.checkpoint = self.total
            elif moved:
                self.checkpoint = max(self.checkpoint,1)
        self.won = self.checkpoint == self.total
        return Transition(float(self.checkpoint - before), self.won, False)

    def success(self):
        return self.won

    def metrics(self):
        return {"progress": self.checkpoint / self.total if self.total else 0.0,
                "checkpoints": self.checkpoint, "total_checkpoints": self.total,
                "won": int(self.won), "steps": self.steps}

    def fingerprint(self):
        return state_hash({"game": self.instance["game_id"], "checkpoint": self.checkpoint, "steps": self.steps})

    def frame(self):
        return np.asarray(Image.open(io.BytesIO(self.obs)).convert("RGB"))

    def close(self):
        self.browser.close()
        self.driver.stop()
        self.server.shutdown()

    def _serve(self, assets):
        page_dir = Path(tempfile.mkdtemp(prefix="vgb-page-"))
        bundle = page_dir / "game.jsdos"
        source = self.dir / "game.jsdos"
        if source.is_file():
            bundle.write_bytes(source.read_bytes())
        else:
            bundle.write_bytes(_bundle(self.instance["game_id"], self.game["url"]).read_bytes())
        vendor = page_dir / "vendor/js-dos"
        origin = self.dir / "vendor/js-dos"
        for name in JSDOS:
            target = vendor / name
            target.parent.mkdir(parents=True, exist_ok=True)
            if (origin / name).is_file():
                target.write_bytes((origin / name).read_bytes())
            else:
                target.write_bytes(_jsdos(name))
        (page_dir / "index.html").write_text(PAGE)
        handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=str(page_dir), **k)
        server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server

    def _wait_canvas(self):
        for _ in range(90):
            if self.page.evaluate("""() => {function w(r){let c=0;for(const e of r.querySelectorAll('*')){if(e.tagName==='CANVAS')c++;if(e.shadowRoot)c+=w(e.shadowRoot);}return c;}return w(document);}"""):
                return
            time.sleep(1)
        raise TimeoutError("js-dos canvas did not appear")

    def _canvas_box(self):
        return self.page.evaluate("""() => {function f(r){for(const e of r.querySelectorAll('*')){
            if(e.tagName==='CANVAS'){const b=e.getBoundingClientRect();
              return {x:b.x,y:b.y,width:b.width,height:b.height};}
            if(e.shadowRoot){const v=f(e.shadowRoot);if(v)return v;}}return null;}return f(document);}""")

    def _paused(self, paused):
        self.page.evaluate("(p) => window.__dos.setPaused(p)", paused)
        time.sleep(0.2)

    def _shot(self):
        for _ in range(30):
            box = self._canvas_box()
            if box and box["width"] > 100 and box["height"] > 100:
                raw = Image.open(io.BytesIO(self.page.screenshot(type="png", clip=box))).convert("RGB")
                buffer = io.BytesIO()
                raw.resize((640, 400), Image.LANCZOS).save(buffer, format="PNG")
                return buffer.getvalue()
            time.sleep(1)
        raise TimeoutError("game canvas has no size")

    def _png(self):
        return base64.b64encode(self.obs).decode()

    def _point(self, value):
        x, y = map(int,value.split(","))
        box = self._canvas_box()
        # The game reports a 640x400 canvas, but TIM uses only the upper 375 lines.
        if self.instance["game_id"] == "incredible-machine":
            y = round(min(y,374)*375/400)
        return (box["x"] + min(x,639) * box["width"] / 640,
                box["y"] + min(y,399) * box["height"] / 400)

    def _act(self, action):
        kind, _, value = action.partition(" ")
        keyboard, mouse = self.page.keyboard, self.page.mouse
        if kind == "wait":
            time.sleep(float(value))
        elif kind in ("press_key","hold_key","click"):
            keys, _, seconds = value.partition(",")
            parts = [k for k in keys.split("+") if k and (kind!="click" or k not in ("left","right"))]
            held = []
            try:
                for key in (parts[:-1] if kind=="press_key" else parts):
                    keyboard.down(_key(key))
                    held.append(_key(key))
                if kind == "press_key":
                    keyboard.press(_key(parts[-1]), delay=100)
                elif kind == "hold_key":
                    time.sleep(float(seconds or 0.5))
                else:
                    mouse.click(*self.pointer,button="right" if keys.startswith("right") else "left",delay=100)
            finally:
                for key in reversed(held):
                    keyboard.up(key)
        elif kind in ("move","drag"):
            target = self._point(value)
            if kind == "drag":
                mouse.down()
            try:
                mouse.move(*target, steps=8 if kind=="drag" else 1)
                self.pointer = target
            finally:
                if kind == "drag":
                    mouse.up()
        elif kind in ("scroll_up","scroll_down"):
            mouse.wheel(0, int(value) * (-1 if kind=="scroll_up" else 1))
        elif kind == "write":
            for char in value:
                keyboard.press(char,delay=50)
        else:
            raise ValueError(f"unknown action {action!r}")
