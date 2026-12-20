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


# GameWorld exposes the native single-player sport without a final whistle
# or an opponent difficulty selector. The suite sets the clock and boost cap.
LIMITS = {"open": (64, 64), "standard": (52, 24), "limited-boost": (44, 20), "sprint": (38, 16)}
SEEDS = (42, 43, 44)


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.period_limit, self.budget = LIMITS[self.family]
        self.completed = []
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
        seed = SEEDS[len(self.completed)]
        self.boosts = 0
        self.page = self.browser.new_page(viewport={"width": 1024, "height": 384})
        self.page.add_init_script(f"sessionStorage.setItem('__gameworld_seed_25_rocket-league-2d', '{seed}')")
        self.cdp = self.page.context.new_cdp_session(self.page)

        def serve(route):
            url = urlsplit(route.request.url)
            path = (root / unquote(url.path).lstrip("/")).resolve()
            if url.netloc == "pitch.test" and path.is_relative_to(root) and path.is_file():
                route.fulfill(path=path)
            else:
                route.abort()

        self.page.route("**/*", serve)
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        self.page.clock.install(time=start)
        self.page.clock.pause_at(start + timedelta(seconds=1))
        self.page.goto(ORIGIN + "/index.html?player=1", wait_until="domcontentloaded")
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
            raise RuntimeError("Unexpected kickoff")
        self.steps = 0
        self.capture()

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(True, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(MOVES)},
                "actions": "Hold one movement for 160 milliseconds of match time.",
                "goal": (f"Maximize goal share over three kickoffs. Each lasts at most "
                         f"{self.period_limit} actions with {self.budget} boosts.")}

    def capture(self):
        # DevTools captures the composited frame without advancing the paused game clock.
        shot = self.cdp.send("Page.captureScreenshot", {"format": "png", "fromSurface": True})
        data = b64decode(shot["data"])
        with Image.open(BytesIO(data)) as image:
            self.rgb = np.array(image.convert("RGB"))

    def frame(self):
        return self.rgb

    def done(self):
        return len(self.completed) == len(SEEDS)

    def observe(self):
        own, against = self.totals()
        return {"image_png_base64": png(self.rgb), "goals_for": own, "goals_against": against,
                "period": min(len(SEEDS), 1 + len(self.completed)), "period_step": self.steps,
                "boosts_left": self.budget - self.boosts}

    def step(self, action):
        if action not in MOVES or self.done():
            raise ValueError("Invalid input or finished match")
        keys = MOVES[action]
        if "Space" in keys:
            if self.boosts < self.budget:
                self.boosts += 1
            else:
                keys = tuple(key for key in keys if key != "Space")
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
        if own or against or self.steps == self.period_limit:
            self.completed.append({"seed": self.state["seed"], "goals_for": own, "goals_against": against,
                                   "steps": self.steps, "boosts": self.boosts})
            if not self.done():
                self.page.close()
                self.load()
                return Transition(float(own - against), False)
        self.capture()
        return Transition(float(own - against), self.done())

    def score(self):
        metrics = self.state["metrics"]
        score = metrics["goals_for"], metrics["goals_against"]
        if any(type(value) is not int for value in score) or score not in ((0, 0), (1, 0), (0, 1)):
            raise RuntimeError("Unexpected native kickoff score")
        return score

    def totals(self):
        return tuple(sum(row[key] for row in self.completed) for key in ("goals_for", "goals_against"))

    def success(self):
        own, against = self.totals()
        return self.done() and own > against

    def metrics(self):
        own, against = self.totals()
        # Stopping after a single winning kickoff cannot lock in a perfect score.
        remaining = len(SEEDS) - len(self.completed)
        return {"periods": [dict(row) for row in self.completed], "goals_for": own, "goals_against": against,
                "current_steps": 0 if self.done() else self.steps,
                "current_boosts": 0 if self.done() else self.boosts,
                "goal_share": own / max(1, own + against + remaining), "success": int(self.success())}

    def fingerprint(self):
        board = self.state["game_state"]
        return state_hash({"seed": self.state["seed"], "room": board["environment"]["room_name"],
                           "player": board["player"], "entities": board["entities"],
                           "score": self.score(), "steps": self.steps})

    def close(self):
        self.stack.close()
