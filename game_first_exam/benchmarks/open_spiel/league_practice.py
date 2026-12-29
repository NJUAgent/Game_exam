"""Run the three public examples of a track against a seeded random opponent."""
import argparse
import importlib.util
from pathlib import Path
from random import Random

from league_game import play

# These are public training cases. Official matches are generated separately.
EXAMPLES = {
    "oware": [
        ({"num_houses_per_player": 4, "num_seeds_per_house": 3}, [1, 2]),
        ({"num_houses_per_player": 6, "num_seeds_per_house": 4}, []),
        ({"num_houses_per_player": 6, "num_seeds_per_house": 4}, [2, 3]),
    ],
    "dots-and-boxes": [
        ({"num_rows": 2, "num_cols": 3}, [1, 8]),
        ({"num_rows": 2, "num_cols": 4}, []),
        ({"num_rows": 3, "num_cols": 3}, [2, 4, 7]),
    ],
    "backgammon": [({}, []), ({}, []), ({}, [])],
}


def examples(track):
    for seed, (parameters, opening) in enumerate(EXAMPLES[track], start=1):
        yield {"game": track.replace("-", "_"), "parameters": parameters, "opening": opening, "seed": seed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("track", choices=EXAMPLES)
    parser.add_argument("controller", type=Path)
    args = parser.parse_args()
    for number, case in enumerate(examples(args.track), start=1):
        for seat in (0, 1):
            spec = importlib.util.spec_from_file_location("controller", args.controller)
            controller = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(controller)
            rng = Random(case["seed"])

            def choose(player, observation):
                if player == seat:
                    return controller.act(observation)
                return rng.choice(observation["legal_actions"])["id"]

            outcome = play(case, choose)
            print(f"Example {number}, seat {seat}  {outcome}")


if __name__ == "__main__":
    main()
