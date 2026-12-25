"""Run all public read-only examples against fresh isolated HTTP sessions."""
from concurrent.futures import ThreadPoolExecutor
import contextlib
import hashlib
from http.server import HTTPServer
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / p) for p in ('game_first_exam/runtime', 'game_first_exam/benchmarks/spacechem',
                                        'scripts', 'shared/connection')]
from adapter import Adapter
from game_schemas import load_schema
from server import Game, Handler
from spacechem_client import SpaceChem


def example(code, url):
    with patch.dict('os.environ', {'GAME_URL': url}), contextlib.redirect_stdout(io.StringIO()):
        state = {}
        exec(compile(code, 'instruction.md', 'exec'), state)
        assert state['s']['step'] == 0
        assert state['s']['observation']['runs'] == 0
        assert isinstance(state['g'], SpaceChem)
        return state['p']


def main():
    load_schema('spacechem')
    root = ROOT / 'game_first_exam'
    manual = root / 'benchmarks/spacechem/manual.md'
    manifest = json.loads((root/'images/spacechem-files/FILES.json').read_text())
    assert manifest['files'][manual.name] == hashlib.sha256(manual.read_bytes()).hexdigest()
    tasks = sorted((root/'tasks/spacechem').glob('*-standard'))
    assert len(tasks) == 55
    with HTTPServer(('127.0.0.1', 0), Handler) as http, ThreadPoolExecutor(max_workers=1) as executor:
        http.timeout = .02
        for task in tasks:
            doc = (task/'instruction.md').read_text()
            cfg = json.loads((task/'tests/instance.json').read_text())
            assert cfg['env_id'] in doc and f"{cfg['seconds']} seconds" in doc
            assert '/app/manual.md' in doc and 'wrap at edges' not in doc
            assert "/manual.md /app/manual.md" in (task/'environment/Dockerfile').read_text()
            code = doc.split('```python\n')[1].split('```')[0]
            with TemporaryDirectory() as tmp:
                game = Game.open(Adapter, cfg, task, tmp, cfg['seconds'])
                http.game = game
                before = game.adapter.fingerprint()
                job = executor.submit(example, code, f'http://127.0.0.1:{http.server_port}')
                while not job.done():
                    http.handle_request()
                puzzle = job.result()
                assert game.adapter.fingerprint() == before and game.steps == 0
                assert puzzle['level']['name'] == cfg['env_id']
                for target in puzzle['targets']:
                    assert f'{target} × ' in doc
                game.close()
                print(cfg['family'], 'ok', flush=True)


if __name__ == '__main__':
    main()
