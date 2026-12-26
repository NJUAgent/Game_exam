"""Trusted dispatcher with one private interpreter process and session per role."""
from contextlib import ExitStack
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import socketserver

from pydantic_monty import Monty, MontyRuntimeError, MontySyntaxError

POLICY = dict(datetime=datetime(2000, 1, 1, tzinfo=timezone.utc), sleep='zero',
              process_time='zero', random_start={'seed': 1234})
LIMITS = dict(max_memory=8_000_000, max_feed_duration_secs=0.5, max_recursion_depth=128)


class Role:
    def __init__(self, session):
        self.session = session
        self.loaded = False

    def evaluate(self, request):
        if not self.loaded:
            self.session.feed_run(request['source'] + '\n_pogema_policy = Policy()', print_callback=lambda *_: None)
            self.loaded = True
        action = self.session.feed_run('_pogema_policy.act(_local_view)', inputs={'_local_view': request['view']},
                                       print_callback=lambda *_: None)
        if type(action) is not int or not 0 <= action < 5:
            raise ValueError('invalid role action')
        return action


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        self.connection.settimeout(5)
        request = json.loads(self.rfile.readline(65537))
        if request == {'reset': True}:
            self.server.reset_roles()
            self.wfile.write(b'{"reset":true}\n')
            return
        if set(request) == {'check_source'}:
            view = [[[0] * 11 for _ in range(11)] for _ in range(3)]
            view[1][5][5] = view[2][5][6] = 1
            try:
                with Monty(max_processes=1) as probe, probe.checkout(os_policy=POLICY, limits=LIMITS) as session:
                    Role(session).evaluate({'source': request['check_source'], 'view': view})
            except (MontyRuntimeError, MontySyntaxError, ValueError):
                self.wfile.write(b'{"valid":false}\n')
            else:
                self.wfile.write(b'{"valid":true}\n')
            return
        index = request['role']
        roles = self.server.roles
        if type(index) is not int or not 0 <= index < len(roles):
            self.wfile.write(b'{"error":"invalid role"}\n')
            return
        try:
            reply = {'action': roles[index].evaluate(request)}
        except (MontyRuntimeError, MontySyntaxError, ValueError):
            reply = {'policy_failed': True}
        self.wfile.write(json.dumps(reply).encode() + b'\n')


if __name__ == '__main__':
    count = int(os.environ['POGEMA_ROLES'])
    if count not in (4, 16, 32):
        raise ValueError('invalid frozen role count')
    path = Path('/channel') / 'dispatch.sock'
    path.unlink(missing_ok=True)
    with ExitStack() as stack:
        server = stack.enter_context(socketserver.UnixStreamServer(str(path), Handler))
        sessions = stack.enter_context(ExitStack())

        def reset_roles():
            sessions.close()
            pool = sessions.enter_context(Monty(max_processes=count))
            server.roles = [Role(sessions.enter_context(pool.checkout(os_policy=POLICY, limits=LIMITS)))
                            for _ in range(count)]

        server.reset_roles = reset_roles
        reset_roles()
        server.serve_forever()
