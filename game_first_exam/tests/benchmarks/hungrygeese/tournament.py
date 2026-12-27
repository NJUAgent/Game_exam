"""Independent native four-way round robin. Rotate all seats on each map."""
from collections import Counter
from pathlib import Path
import random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "benchmarks/hungrygeese"))
from kaggle_environments.core import Environment
from kaggle_environments.envs.hungry_geese import hungry_geese as native
from bots import Controller


def match(seed, tiers):
    random.seed(seed)
    env = Environment(specification=native.specification, configuration={"episodeSteps": 200},
                      interpreter=native.interpreter, renderer=native.renderer, html_renderer=native.html_renderer)
    env.reset(len(tiers))
    bots = [Controller(t, env.configuration) for t in tiers]
    while not env.done:
        obs = env.state[0].observation
        moves = [bot(obs, i) if env.state[i].status == "ACTIVE" else "NORTH" for i, bot in enumerate(bots)]
        env.step(moves)
    scores = [p.reward for p in env.state]
    return tiers[scores.index(max(scores))] if scores.count(max(scores)) == 1 else "draw"


if __name__ == "__main__":
    tiers = ["greedy", "search", "pressure", "probe"]
    wins = Counter()
    for seed in range(8001, 8101):
        for i in range(len(tiers)):
            wins[match(seed, tiers[i:] + tiers[:i])] += 1
        if seed % 10 == 0:
            print(seed, dict(wins), flush=True)
