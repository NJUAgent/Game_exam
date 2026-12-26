"""Compare fixed CE runs with a separate checkout of the upstream SChem engine."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
BENCH = ROOT / 'game_first_exam/benchmarks/spacechem'
PIN = '019dbb829351fa52cbf6b5b15896ef1051a9f311'


def atoms(molecule):
    return sorted((tuple(pos), atom.element.atomic_num,
                   sorted((str(direction), order) for direction, order in atom.bonds.items()))
                  for pos, atom in molecule.atom_map.items())


def state(sim):
    row = [sim.cycle, [output.current_count for output in sim.outputs]]
    for component in sim.components:
        part = [component.type, getattr(component, 'num_inputs', None)]
        for w in getattr(component, 'waldos', ()):
            part.append((str(w.position), str(w.direction), w.molecule is not None,
                         w.is_stalled, w.is_rotating))
        part.extend(atoms(m) for m in getattr(component, 'molecules', ()))
        for pipe in component.out_pipes:
            part.append([None if m is None else atoms(m) for m in pipe.to_list(sim.cycle)])
        row.append(part)
    return json.dumps(row, separators=(',', ':')).encode()


def run(engine):
    sys.path.insert(0, str(engine))
    import schem
    assert Path(schem.__file__).resolve().parent == engine / 'schem'
    if engine == BENCH:
        from simulation import load
    for task in sorted((ROOT/'game_first_exam/tasks/spacechem').glob('*-standard')):
        cfg = json.loads((task/'tests/instance.json').read_text())
        assert cfg['seed'] == 0
        for ce in sorted((task/'solution').glob('design*.txt')):
            text = ce.read_text()
            sim = load(cfg['env_id'], text) if engine == BENCH else schem.Solution(text)
            trace = hashlib.sha256(state(sim))
            score = sim.run(max_cycles=25000000, hash_states=0,
                            cycle_handler=lambda s: trace.update(state(s)))
            trace.update(state(sim))
            print(task.name, ce.name, *score, trace.hexdigest())


def compare(upstream):
    head = subprocess.check_output(['git', '-C', upstream, 'rev-parse', 'HEAD'], text=True)
    assert head.strip() == PIN
    subprocess.run(['git', '-C', upstream, 'diff', '--exit-code', 'HEAD', '--', 'schem'], check=True)
    for path in (BENCH/'schem').glob('*.py'):
        assert path.read_bytes() == (upstream/'schem'/path.name).read_bytes(), path
    def traces(engine):
        return subprocess.check_output([sys.executable, __file__, engine, '--worker'], text=True).splitlines()
    expected = traces(upstream)
    actual = traces(BENCH)
    assert len({line.split()[0] for line in expected}) == 55
    for reference, observed in zip(expected, actual, strict=True):
        assert reference == observed, (reference, observed)
    cycles = sum(int(line.split()[2]) for line in expected)
    print(f'55 puzzles, {len(expected)} designs, {cycles} scored cycles matched SChem {PIN}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    (run if args.worker else compare)(args.checkout.resolve())
