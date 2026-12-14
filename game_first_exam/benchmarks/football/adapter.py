"""Native Google Research Football Academy scenarios."""
from importlib.metadata import version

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
            stacked=False, render=True, number_of_left_players_agent_controls=1,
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
        return self.env.render(mode="rgb_array")

    def close(self):
        self.env.close()
