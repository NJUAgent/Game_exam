"""Local CLI. Default is read-only. Only an explicitly selected task may start."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from adapter import Adapter, RejectedInput
from instance_schema import digest, profile
from windows_backend import NativeTaskSession


def check(session):
    from lolworld_env import list_queues
    from lolworld_env.input_settings import INPUT_SETTINGS_PATH, SKILL_QUICKBINDS
    from importlib import import_module
    champion = import_module('task.' + session.task.id).CHAMPION_ID
    get = lambda path: session.client.request('GET', path)
    pages = get('/lol-perks/v1/pages')
    bindings = get(INPUT_SETTINGS_PATH).get('Quickbinds', {})
    available = get('/lol-champions/v1/owned-champions-minimal')
    checks = {
        'editable_first_page': bool(pages and pages[0].get('isEditable')),
        'normal_cast_supported': all(k in bindings for k in SKILL_QUICKBINDS),
        'champion_available': any(c.get('id') == champion and
            (c.get('ownership', {}).get('owned') or c.get('freeToPlay')) for c in available),
        'blind_custom': any(q.get('isCustom') and q.get('isEnabled')
            and q.get('queueAvailability') == 'Available' and q.get('gameMode') == 'CLASSIC'
            and q.get('mapId') == 11 and q.get('pickMode') == 'SimulPickStrategy'
            for q in list_queues(session.client)),
    }
    print(json.dumps(checks), flush=True)
    if not all(checks.values()):
        raise RuntimeError('native game prerequisites not met')


def serve(adapter, reader, writer):
    for line in iter(lambda: reader.readline(16385), b''):
        if len(line) > 16384:
            raise ValueError('oversized message')
        msg = json.loads(line)
        op = msg['op']
        if msg.get('instance_sha256') != digest(adapter.instance):
            raise ValueError('unarmed task')
        if op == 'step':
            try:
                reply = adapter.step(msg['action'])
            except RejectedInput:
                reply = {'invalid_action': True}
        elif op in ('spec', 'observe', 'status', 'finish'):
            reply = getattr(adapter, op)()
        else:
            raise ValueError('unknown operation')
        writer.write(json.dumps(reply, allow_nan=False).encode() + b'\n')
        writer.flush()
        if op == 'finish':
            return


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path(__file__).with_name('upstream'))
    parser.add_argument('--task', type=int, choices=[1, 4], default=1)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--smoke', action='store_true')
    mode.add_argument('--ssh', help='SSH alias for one private sim relay')
    args = parser.parse_args()
    if args.smoke and args.task != 1:
        parser.error('the quick test is for Caitlyn only')
    instance = profile(args.task)
    session = NativeTaskSession(args.root, args.task)
    check(session)
    adapter = Adapter(instance, session)
    try:
        if args.smoke:
            first = adapter.observe()
            print('Received native PNG, encoded length', len(first['observation']['image_png_base64']))
            adapter.step({'action_type': 'PRESS', 'key': 'space'})
            adapter.step('DONE')
            print(json.dumps(adapter.finish()))
        elif args.ssh:
            with subprocess.Popen(['ssh', '-T', '-o', 'StrictHostKeyChecking=yes',
                    '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=3', '--', args.ssh,
                    'python3 ~/GameExam/LOLPlay/deployment/relay.py'],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE) as channel:
                serve(adapter, channel.stdout, channel.stdin)
                if channel.wait(timeout=30):
                    raise RuntimeError('SSH relay failed')
    finally:
        adapter.close()


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        # Never echo process command lines, tokens or API response bodies.
        print('LOLPlay error:', type(exc).__name__, getattr(exc, 'status', ''),
              'at', end=' ', file=sys.stderr)
        import traceback
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        print(Path(frame.filename).name, frame.name, frame.lineno, file=sys.stderr)
        sys.exit(1)
