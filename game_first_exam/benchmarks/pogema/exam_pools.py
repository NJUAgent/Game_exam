"""Freeze private holdouts outside the repository and publish only their commitments."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from secrets import randbelow

from adapter import Adapter
from server import digest


def practice_seed(count, index):
    if count not in (16, 32) or type(index) is not int or not 0 <= index < 64:
        raise ValueError('practice index must be 0..63')
    return 10000 * count + index


def inspect_map(count, seed):
    env = Adapter(dict(size=16, num_agents=count, seed=seed))
    try:
        walls = env.env.unwrapped.grid.get_obstacles(ignore_borders=True)
        return {'initial': env.fingerprint(), 'layout': hashlib.sha256(walls.tobytes()).hexdigest()}
    finally:
        env.close()


def freeze(directory):
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    reserved = {41, 42, *range(100, 120)}
    layouts, states = set(), set()
    for n in (16, 32):
        for seed in [*sorted({41, 42, *range(100, 120)}), *(practice_seed(n, i) for i in range(64))]:
            item = inspect_map(n, seed)
            reserved.add(seed)
            layouts.add(item['layout'])
            states.add(item['initial'])
    for n in (16, 32):
        rows = []
        while len(rows) < 10:
            seed = randbelow(2**31)
            if seed in reserved:
                continue
            item = inspect_map(n, seed)
            if item['layout'] in layouts or item['initial'] in states:
                continue
            reserved.add(seed)
            layouts.add(item['layout'])
            states.add(item['initial'])
            rows.append(dict(seed=seed, **item))
        path = directory / f'{n}.json'
        with path.open('x') as stream:
            os.fchmod(stream.fileno(), 0o600)
            json.dump(rows, stream)
        print(n, digest(rows))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('new_private_directory', type=Path)
    freeze(parser.parse_args().new_private_directory)
