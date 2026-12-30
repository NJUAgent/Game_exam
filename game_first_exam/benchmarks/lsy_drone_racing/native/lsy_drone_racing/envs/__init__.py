"""Only the single-player simulation is registered in the game image."""
from gymnasium import register

register(id="DroneRacing-v0", entry_point="lsy_drone_racing.envs.drone_race:DroneRaceEnv",
         max_episode_steps=1500, disable_env_checker=True)
