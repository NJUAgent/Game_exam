"""Native Google Research Football Academy scenarios."""
from importlib.metadata import version

import numpy as np
from PIL import Image, ImageDraw

from contracts import Capabilities, Transition
from encoding import state_hash
from gfootball.env import create_environment
from gfootball.env.football_action_set import get_action_set

PUBLIC_FIELDS = ("left_team", "left_team_direction", "left_team_active", "right_team",
                 "right_team_direction", "right_team_active", "ball", "ball_direction",
                 "ball_owned_team", "ball_owned_player", "active", "sticky_actions",
                 "score", "game_mode", "steps_left")


class Adapter:
    def __init__(self, instance, assets=None):
        if version("gfootball") != instance["engine_version"]:
            raise ValueError("Football version mismatch")
        self.env = create_environment(
            env_name=instance["env_id"], representation="raw", rewards="scoring",
            stacked=False, render=False, number_of_left_players_agent_controls=1,
            other_config_options={"game_engine_random_seed": instance["seed"], "action_set": "default"},
        )
        self.actions = {str(action): index for index, action in enumerate(get_action_set({"action_set": "default"}))}
        self.obs = self.env.reset()[0]
        self.total_return = 0.0

    def spec(self):
        return {"adapter_version": "1.0.0",
                "capabilities": Capabilities(images=False, action_mode="enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(self.actions)}}

    def observe(self):
        return {key: value.tolist() if hasattr(value, "tolist") else value
                for key in PUBLIC_FIELDS for value in [self.obs[key]]}

    def step(self, action):
        obs, reward, done, _ = self.env.step(self.actions[action])
        self.obs = obs[0]
        self.total_return += float(reward)
        return Transition(float(reward), bool(done))

    def success(self):
        return bool(self.obs["score"][0] > 0)

    def metrics(self):
        home, away = map(int, self.obs["score"])
        return {"success": int(self.success()), "native_return": self.total_return,
                "home_goals": home, "away_goals": away}

    def fingerprint(self):
        return state_hash({key: value for key, value in self.obs.items() if key != "frame"})

    def frame(self):
        # The native 3D renderer is used for showcase replays outside the timed service.
        # Render the same live tracking data here so engine stepping stays headless.
        width, height = 640, 352
        image = Image.new("RGB", (width, height), "#235834")
        draw = ImageDraw.Draw(image)
        draw.rectangle((24, 24, width - 24, height - 24), outline="#c1d5c7", width=2)
        draw.line((width // 2, 24, width // 2, height - 24), fill="#c1d5c7", width=2)

        def dot(x, y, radius, color):
            px = int(width / 2 + x * (width / 2 - 28))
            py = int(height / 2 + y * (height - 56))
            draw.ellipse((px - radius, py - radius, px + radius, py + radius), fill=color)

        for team, color in (("left_team", "#55b6ff"), ("right_team", "#fb735e")):
            for (x, y), active in zip(self.obs[team], self.obs[f"{team}_active"]):
                if active:
                    dot(x, y, 6, color)
        dot(*self.obs["ball"][:2], 4, "white")
        home, away = self.obs["score"]
        draw.text((26, 7), f"{home} - {away}", fill="white")
        return np.asarray(image)

    def close(self):
        self.env.close()
