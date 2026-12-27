"""GameWorld 25_01, played against the native single-player opponent."""
from base64 import b64decode
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import unquote, urlsplit

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

from contracts import Capabilities, Transition
from encoding import png, state_hash

MOVES = {"wait": (), "left": ("a",), "right": ("d",), "brake": ("s",),
         "jump": ("w",), "jump_left": ("a", "w"), "jump_right": ("d", "w"),
         "boost_left": ("a", "Space"), "boost_right": ("d", "Space"),
         "jump_boost_right": ("d", "w", "Space"), "jump_boost_left": ("a", "w", "Space")}
ORIGIN = "http://pitch.test"


class Adapter:
    def __init__(self, instance, assets=None):
        self.max_steps = instance["max_steps"]
        self.seed = instance["seed"]
        self.goals = []
        self.stack = ExitStack()
        try:
            self.root = (Path(assets) / "game").resolve(strict=True)
            driver = self.stack.enter_context(sync_playwright())
            self.browser = driver.chromium.launch(args=["--mute-audio"])
            self.stack.callback(self.browser.close)
            self.load()
        except BaseException:
            self.close()
            raise

    def load(self):
        root = self.root
        seed = self.seed
        self.page = self.browser.new_page(viewport={"width": 1024, "height": 384})
        self.page.add_init_script(f"sessionStorage.setItem('__gameworld_seed_25_rocket-league-2d', '{seed}')")
        self.cdp = self.page.context.new_cdp_session(self.page)

        def serve(route):
            url = urlsplit(route.request.url)
            path = (root / unquote(url.path).lstrip("/")).resolve()
            if url.netloc == "pitch.test" and url.path == "/index.html":
                route.fulfill(content_type="text/html", body="<!doctype html>")
            elif url.netloc == "pitch.test" and path.is_relative_to(root) and path.is_file():
                route.fulfill(path=path)
            else:
                route.abort()

        self.page.route("**/*", serve)
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.page.clock.install(time=start)
        self.page.clock.pause_at(start + timedelta(seconds=1))
        self.page.goto(ORIGIN + "/index.html?player=1", wait_until="networkidle")
        # Align the empty document before loading any game scripts. GameMaker
        # seeds its own generator from the first animation frame's milliseconds.
        self.page.clock.run_for(self.page.evaluate("16 - performance.now() % 16"))
        self.page.clock.set_system_time(start + timedelta(seconds=1, milliseconds=seed - 16))
        self.page.set_content((root / "index.html").read_text(), wait_until="networkidle")
        # Stop on the first playable animation frame, including on a cold browser cache.
        for _ in range(2500):
            self.page.clock.run_for(16)
            state = self.page.evaluate("() => window.gameAPI?.getState()")
            if state and state["is_actionable"]:
                if state["game_state"]["environment"]["room_name"] == "rm_game":
                    self.state = state
                    break
        else:
            raise RuntimeError("Single-player match did not start")
        if self.score() != (0, 0) or self.state["seed"] != seed:
            raise RuntimeError("Unexpected opening score or seed")
        self.steps = 0
        self.capture()

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(True, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(MOVES)},
                "actions": "Hold one movement for 160 milliseconds of match time.",
                "goal": f"Finish ahead in one continuous match of up to {self.max_steps} actions."}

    def capture(self):
        # DevTools captures the composited frame without advancing the paused game clock.
        shot = self.cdp.send("Page.captureScreenshot", {"format": "png", "fromSurface": True})
        data = b64decode(shot["data"])
        with Image.open(BytesIO(data)) as image:
            self.rgb = np.array(image.convert("RGB"))

    def frame(self):
        return self.rgb

    def done(self):
        return self.state["terminal"]["isTerminal"] or self.steps == self.max_steps

    def observe(self):
        own, against = self.score()
        return {"image_png_base64": png(self.rgb), "goals_for": own, "goals_against": against}

    def step(self, action):
        if action not in MOVES or self.done():
            raise ValueError("Invalid input or finished match")
        previous_for, previous_against = self.score()
        keys = MOVES[action]
        for key in keys:
            self.page.keyboard.down(key)
        try:
            self.page.clock.run_for(160)
        finally:
            for key in reversed(keys):
                self.page.keyboard.up(key)
        self.steps += 1
        self.state = self.page.evaluate("gameAPI.getState()")
        own, against = self.score()
        # The game controls the ball and cars after a goal. Keep the same
        # page and record the score change once, even during its animation.
        if (own, against) != (previous_for, previous_against):
            self.goals.append({"step": self.steps, "goals_for": own, "goals_against": against})
        self.capture()
        reward = (own - previous_for) - (against - previous_against)
        return Transition(float(reward), terminated=self.state["terminal"]["isTerminal"])

    def score(self):
        metrics = self.state["metrics"]
        score = metrics["goals_for"], metrics["goals_against"]
        if self.state["seed"] != self.seed or any(type(v) is not int or v < 0 for v in score):
            raise RuntimeError("Unexpected native seed or score")
        return score

    def success(self):
        own, against = self.score()
        return self.done() and own > against

    def metrics(self):
        own, against = self.score()
        # A player cannot stop after the first goal to keep a perfect share.
        share = own / max(1, own + against) if self.done() else 0.0
        return {"seed": self.state["seed"], "goals": [dict(row) for row in self.goals],
                "goals_for": own, "goals_against": against, "goal_share": share,
                "native_terminal": self.state["terminal"]["isTerminal"],
                "success": int(self.success())}

    def fingerprint(self):
        board = self.state["game_state"]
        return state_hash({"seed": self.state["seed"], "room": board["environment"]["room_name"],
                           "player": board["player"], "entities": board["entities"],
                           "score": self.score(), "steps": self.steps})

    def close(self):
        self.stack.close()
