"""Run from the repository root. Exercise the real HTTP transport without Harbor."""
from concurrent.futures import ThreadPoolExecutor
from http.server import HTTPServer
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT/p) for p in ('game_first_exam/runtime', 'game_first_exam/benchmarks/spacechem',
                                      'scripts', 'shared/connection')]
from server import Game, Handler
from adapter import Adapter
from spacechem_client import SpaceChem
from game_schemas import load_schema
from grade import grade
from metric_rules import validate_metrics


def play(client, title, paths):
    assert client.spec()['puzzle']['level']['name'] == title
    assert client.simulate('bad CE')['observation']['last']['status'] == 'invalid'
    for path in paths:
        response = client.simulate(path.read_text())
        assert response['observation']['last']['status'] == 'solved', response


def main():
    load_schema('spacechem')
    tasks = sorted((ROOT/'game_first_exam/tasks/spacechem').glob('*-standard'))
    assert len(tasks) == 55
    with HTTPServer(('127.0.0.1', 0), Handler) as http, ThreadPoolExecutor(max_workers=1) as pool:
        http.timeout = .02
        for task in tasks:
            with TemporaryDirectory() as output:
                cfg = json.loads((task/'tests/instance.json').read_text())
                game = Game.open(Adapter, cfg, task, output, cfg['seconds'])
                http.game = game
                client = SpaceChem(f'http://127.0.0.1:{http.server_port}')
                job = pool.submit(play, client, cfg['env_id'], sorted((task/'solution').glob('design*.txt')))
                while not job.done():
                    http.handle_request()
                job.result()
                game.finalize('agent_finished')
                assert game.recorder.error is None
                verdict = grade(game.final, cfg, validate_metrics)
                assert verdict['success'] == 1 and verdict['primary_score'] > 0
                print(cfg['family'], game.steps, verdict['primary_score'], len(game.final['metrics']['designs']), flush=True)
                game.close()


if __name__ == '__main__':
    main()
