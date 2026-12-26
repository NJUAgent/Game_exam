"""Offline cross-check against the exact Wincon explorer snapshot."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'game_first_exam/benchmarks/spacechem'))
from scoring import scores


def main(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != '5edaad3d54d68934c63bfd7c1c2f943763540f31a947c7de33416d263e0df89e':
        raise ValueError('Expected frozen explorer frontier.json')
    data = json.loads(raw)
    tasks = ROOT/'game_first_exam/tasks/spacechem'
    cfg = [json.loads(p.read_text()) for p in tasks.glob('*/tests/instance.json')]
    refs = {v['family']:v['archive'] for v in cfg}
    assert len(refs) == 55 and refs == {p['id']:p['community'] for p in data['puzzles']}
    seen = set()
    for e in data['episodes']:
        key = e['puzzle'], e['model']
        assert key not in seen
        seen.add(key)
        actual = scores([p['scores'] for p in e['points']], refs[e['puzzle']])
        assert actual['success'] == e['solved']
        for field, source in [('record_proximity', 'proximity'), ('sum_score', 'sum_proximity'),
                              ('hypervolume_3d', 'hypervolume'), ('frontier_coverage', 'frontier_coverage')]:
            assert abs(actual[field] - (e[source] or 0)) <= .000051, (key, field)
    assert len(seen) == 880
    print('55 frozen archives and 880 episodes match all four scoring metrics')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
