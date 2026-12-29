"""Drive the original browser game with a sealed JavaScript edit and native turns."""
import base64
import copy
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re

import numpy as np
from PIL import Image
from playwright.sync_api import Error, sync_playwright

from contracts import Transition
from instance_schema import ADVANCED, SETUPS
from metric_rules import advanced_score, puzzle_score

HERE = Path(__file__).resolve().parent
LIBS = (
    "jquery.js", "lib/rotjs-library/rot.js", "lib/shortcut.js",
    "lib/codemirror-3.1/lib/codemirror.js", "lib/codemirror-3.1/mode/javascript/javascript.js",
)
SCRIPTS = (
    "game", "codeEditor", "display", "dynamicObject", "inventory", "map", "objects",
    "player", "reference", "sound", "validate", "ui",
)
HTML = """<!doctype html><meta charset="utf-8"><title>Untrusted</title>
<div id="screenPane"><canvas id="drawingCanvas"></canvas><div id="dummyDom"></div>
<div id="screen"></div><div id="inventory"></div><div id="chapter"></div></div>
<div id="editorPane"><textarea id="editor"></textarea></div>
<div hidden><textarea id="notepadTextarea"></textarea></div>
<iframe id="user_code" style="display:none"></iframe>"""
REGION = re.compile(r"#BEGIN_EDITABLE#(.*?)#END_EDITABLE#|#\{#(.*?)#\}#", re.S)
# Bind only declared public level locals. Never splice guest text into Chromium.
LOCALS = {
    "robot-nav": ["map,player,me"], "robot-maze": ["map,player,me"],
    "crisps-contest": ["map,player"], "three-keys": ["map"],
    "pointers": ["map,canvas,t1,t2,i,teleportersAndTraps"],
    "lasers": ["map,player,x1,y1,x2,y2,color,angleInDegrees,length,centerX,centerY", "map,player"],
    "labryinth": ["map,player", "map,me", "map"],
    "soccer": ["map"], "trapped": ["map"],
}


def prepare_edit(source, family, action):
    edits = json.loads(base64.b64decode(action[5:], validate=True).decode("utf-8"))
    regions = list(REGION.finditer(source))
    if (not isinstance(edits, list) or len(edits) != len(regions)
            or not all(x is None or isinstance(x, str) for x in edits)):
        raise ValueError("expected one string or null per region")
    for snippet in edits:
        if snippet is not None:
            snippet.encode("utf-8")
    functions = []
    for i in reversed(range(len(regions))):
        region, body = regions[i], edits[i]
        if body is None:
            functions.insert(0, "null")
            continue
        args = LOCALS[family][i]
        call = f"examSlot({i},{args})"
        if region[2] is not None:
            if family == "labryinth":
                body = "player.killedBy" + body + ";"
                call = f", {call}"
            else:
                body = "return (" + body + ");"
            wrapper = "#{#" + call + "#}#"
        else:
            if family == "soccer":
                body = "let moveGoalie, moveEnemyPlayer;\n" + body + "\nreturn [moveGoalie, moveEnemyPlayer];"
                call = ("var hooks = " + call + "; if (hooks[0]) moveGoalie = hooks[0];"
                        " if (hooks[1]) moveEnemyPlayer = hooks[1]")
            if family == "labryinth" and i == 1:
                body = source[source.index("function moveToward"):source.index("function shuffle")] + body
            wrapper = "#BEGIN_EDITABLE#\n" + call + ";\n#END_EDITABLE#"
        functions.insert(0, f"function({args}) {{\n{body}\n}}")
        source = source[:region.start()] + wrapper + source[region.end():]
    source = source.replace("#START_OF_START_LEVEL#", "#START_OF_START_LEVEL#\n    examStart();")
    if family == "trapped":
        # This bonus level accidentally nests its validator in startLevel.
        # Expose the same trusted function to the native validator and callbacks.
        validator = source[source.index("function validateLevel"):source.index("#END_OF_START_LEVEL#")]
        source += "\n" + validator
    return [source, functions, edits]


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        self.family = instance["family"]
        level, filename, seed = SETUPS[self.family]
        self.advanced = self.family in ADVANCED
        native = Path(os.environ.get("UNTRUSTED_NATIVE", "/opt/untrusted"))
        self.source = (native / "levels" / filename).read_text()
        self.edit = None
        self.failed = False
        self.commands = 0
        self.first = self.second = False
        self.progress = 0
        self.rooms = set()
        self.status = "submit_edit"
        self.runtime = sync_playwright().start()
        self.browser = None
        try:
            self.browser = self.runtime.chromium.launch()
            context = self.browser.new_context(service_workers="block")
            # Serve only a local, fixed document; no sockets or web dependencies.
            url = "http://untrusted.invalid/"
            def serve(route):
                if route.request.url == url:
                    route.fulfill(body=HTML, content_type="text/html")
                elif level is None and route.request.url == url + "levels/" + filename:
                    route.fulfill(body=self.source, content_type="text/plain; charset=utf-8")
                else:
                    route.abort()

            context.route("**/*", serve)
            self.page = context.new_page()
            self.page.goto(url)
            for path in LIBS:
                self.page.add_script_tag(path=native / path)
            self.page.add_script_tag(path="/srv/sandbox.js")
            self.page.evaluate("async () => {await window.examVM;}")
            scripts = "\n".join((native / "scripts" / f"{name}.js").read_text() for name in SCRIPTS)
            util = (native / "scripts/util.js").read_text()
            bridge = (HERE / "bridge.js").read_text()
            self.page.add_script_tag(content=f"{util}\n(function () {{\n{scripts}\n{bridge}\n}})();")
            self.page.evaluate("options => window.startGameExam(options)", {
                "family": self.family, "level": level, "seed": seed, "filename": filename, "source": self.source,
            })
            if level is None:
                self.page.wait_for_function("gameExam.ready()", timeout=5000)
            self.state = self.page.evaluate("gameExam.snapshot()")
            if self.family == "pointers":
                self.rooms.add(tuple(self.state["room"]))
        except BaseException:
            self.close()
            raise

    def spec(self):
        return {"adapter_version": self.instance["adapter_version"], "capabilities": self.instance["capabilities"],
                "action_schema": {"type": "string", "pattern": r"[UDLRWQ]|EDIT [A-Za-z0-9+/]+={0,2}",
                                  "max_length": 3800}}

    def observe(self):
        state = copy.deepcopy(self.state)
        if self.family == "labryinth":
            state["board"] = [["empty" if tile == "invisibleBoulder" else tile for tile in row] for row in state["board"]]
        return {**state, "source": self.source, "edit_locked": self.edit is not None,
                "command_status": self.status, "score": self.metrics()["puzzle_score"]}

    def update_progress(self):
        inventory = self.state["inventory"]
        x, y = self.state["player"]
        if self.family == "labryinth":
            progress = 3 if "blueKey" in inventory else 2 if "yellowKey" in inventory else int(x >= 27)
            self.progress = max(self.progress, progress)
        elif self.family == "trapped":
            self.progress = max(self.progress, sum(x >= n for n in (16, 26, 40)))
        elif self.family == "soccer":
            ball_x = next((a for a, _, kind in self.state["objects"] if kind == "ball"), -1)
            progress = 3 if self.state["goal"] else 2 if ball_x >= 30 else int("phone" in inventory)
            self.progress = max(self.progress, progress)
        elif self.family == "three-keys":
            self.progress = len({"redKey", "greenKey", "blueKey"}.intersection(inventory))
        elif self.family == "pointers":
            self.rooms.add(tuple(self.state["room"]))
            self.progress = min(3, len(self.rooms) - 1)
        elif self.family == "lasers":
            self.progress = max(self.progress, sum(sum(self.state["player"]) >= n for n in (19, 37, 55)))
        elif self.family == "crisps-contest":
            self.first |= "yellowKey" in inventory
            self.second |= "theAlgorithm" in inventory
        else:
            key = "greenKey" if self.family == "robot-nav" else "blueKey"
            self.first |= not any(key in row for row in self.state["board"])
            self.second |= key in inventory

    def step(self, action):
        before = self.metrics()["puzzle_score"]
        self.commands += 1
        try:
            if action.startswith("EDIT "):
                if self.edit is not None:
                    self.status = "already_locked"
                else:
                    self.edit = action
                    payload = prepare_edit(self.source, self.family, action)
                    self.state = self.page.evaluate("args => gameExam.edit(...args)", payload)
                    self.status = "edit_locked"
            elif self.edit is None:
                self.status = "edit_required"
            else:
                self.state = self.page.evaluate("direction => gameExam.move(direction)", action)
                self.status = "turn"
                if not self.state["dead"]:
                    self.update_progress()
        except (ValueError, RecursionError, Error) as exc:
            if isinstance(exc, Error) and (self.page.is_closed() or not self.browser.is_connected()):
                raise
            self.failed = True
            self.status = "edit_failed"
        done = self.failed or self.success() or self.state["dead"]
        return Transition(self.metrics()["puzzle_score"] - before, done)

    def metrics(self):
        common = {"commands": self.commands, "edit_failed": self.failed, "native_death": self.state["dead"]}
        if self.advanced:
            return {**common, "edit_locked": self.edit is not None, "progress": self.progress,
                    "native_exit": self.success(),
                    "puzzle_score": 0 if self.failed else advanced_score(self.family, self.progress, self.success())}
        return {**common, "edit_locked": self.edit is not None, "first_milestone": self.first,
                "second_milestone": self.second, "native_exit": self.success(),
                "puzzle_score": 0 if self.failed else puzzle_score(self.first, self.second, self.success())}

    def success(self):
        return not self.failed and self.state["exited"]

    def fingerprint(self):
        state = {"native": self.state, "level": self.family, "edit": self.edit, "metrics": self.metrics()}
        if self.family == "pointers":
            state["rooms"] = sorted(self.rooms)
        return hashlib.sha256(json.dumps(state, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def frame(self):
        try:
            png = base64.b64decode(self.page.evaluate("gameExam.image()"))
            with Image.open(BytesIO(png)) as image:
                w, h = image.size
                return np.array(image.crop((0, 0, w - w % 2, h - h % 2)).convert("RGB"))
        except (Error, OSError):
            return None  # a missing native frame does not affect the grade

    def close(self):
        try:
            if self.browser:
                self.browser.close()
        finally:
            self.runtime.stop()
