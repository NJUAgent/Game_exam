"""Run the frozen Stage Three schedule using the native game and manual."""
import hashlib
import random


def matches(cfg):
    for group in cfg["groups"]:
        for offset in cfg["offsets"][group]:
            yield group, cfg["seed"] + offset


def reset(seed):
    import numpy as np
    from messenger.envs import StageThree

    random.seed(seed)
    np.random.seed(seed)
    env = StageThree("test")
    env.init_states.sort()
    env.game_variants.sort(key=lambda v: v.path)
    obs, text = env.reset()
    game = env.env.game
    # VGDL has its own RNG for movement, separate from Python's module RNG.
    game.random_generator.seed(seed)
    variant = next(v for v in env.game_variants if v.path == env._envargs["game_file"])
    hazards = (variant.enemy_type, variant.decoy_message_type, variant.decoy_goal_type)
    if variant.goal_type == "fleeing":
        target = "goal"
    elif variant.message_type == "fleeing":
        target = "message"
    else:
        raise ValueError("Expected a fleeing recipient or message")
    group = {("goal", 1): "M1", ("message", 1): "M2", ("message", 2): "M3"}[
        target, hazards.count("chaser")
    ]
    return group, env, obs, text


def run(cfg, connect):
    for group, seed in matches(cfg):
        actual, env, obs, manual = reset(seed)
        if actual != group:
            raise ValueError("Native MESSENGER variant does not match the frozen group")
        rewards, actions, done = [], [], False
        trace = hashlib.sha256()
        update_trace(trace, obs)
        with connect() as call:
            for _ in range(cfg["steps"][cfg["groups"].index(group)]):
                action = call("act", {k: v.tolist() for k, v in obs.items()}, manual)
                if type(action) is not int or action not in range(5):
                    break
                obs, reward, done, _ = env.step(action)
                actions.append(action)
                rewards.append(float(reward))
                update_trace(trace, obs)
                if done:
                    break
        yield dict(group=group, seed=seed, rewards=rewards, actions=actions,
                   done=bool(done), trace=trace.hexdigest())


def update_trace(trace, obs):
    for key in sorted(obs):
        trace.update(obs[key].tobytes())


video_fps = 10


def replay_frames(evidence):
    """Replay only trusted decisions after grading. Never call the controller again."""
    import json
    for line in (evidence / "results.jsonl").read_text().splitlines():
        row = json.loads(line)
        group, env, obs, _ = reset(row["seed"])
        try:
            if group != row["group"]:
                raise ValueError("MESSENGER replay group mismatch")
            trace = hashlib.sha256()
            update_trace(trace, obs)
            done = False
            frame = env.env.render(mode="rgb_array")
            for _ in range(3):
                yield frame
            for action, expected in zip(row["actions"], row["rewards"], strict=True):
                if done:
                    raise ValueError("MESSENGER replay ended early")
                obs, reward, done, _ = env.step(action)
                update_trace(trace, obs)
                if float(reward) != expected:
                    raise ValueError("MESSENGER replay reward mismatch")
                frame = env.env.render(mode="rgb_array")
                yield frame
            if bool(done) != row["done"] or trace.hexdigest() != row["trace"]:
                raise ValueError("MESSENGER replay state mismatch")
            for _ in range(4):
                yield frame
        finally:
            if env.env.renderer is not None:
                env.env.close()


def score(rows):
    from statistics import mean
    pickup = mean(0.5 in r["rewards"] or 1 in r["rewards"] for r in rows)
    delivery = mean(1 in r["rewards"] for r in rows)
    return dict(pickup=pickup, delivery=delivery, score=100 * (pickup + 2 * delivery) / 3,
                missing_submission=int(rows[0]["program_sha256"] == "missing"),
                episodes_with_actions=sum(bool(r["actions"]) for r in rows))
