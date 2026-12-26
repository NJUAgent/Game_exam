"""Specialize only policy failure handling. The synchronous standard server owns each step."""
import copy
import json
import server
from role_client import PolicyFailure


class PolicyHandler(server.Handler):
    def do_POST(self):
        if self.path != '/policy':
            return super().do_POST()
        game = self.server.game
        game.check_time()
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if game.final or game.steps or not 0 < length <= 65536:
                raise ValueError('policy installation closed or invalid payload size')
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict) or set(body) != {'source'}:
                raise ValueError('expected a source string')
            game.adapter.roles.install(body['source'])
            self.reply(200, {'sealed': True})
        except (ValueError, TypeError, RecursionError):
            self.reply(400, {'error': 'invalid or already sealed policy'})


class PolicyGame(server.Game):
    def fault(self, exc, phase):
        if phase == 'step' and isinstance(exc, PolicyFailure):
            self.steps -= 1  # submit reserved the step, but env.step has not executed
            self.adapter.policy_failed = True
            self.finalize('agent_finished')
        else:
            super().fault(exc, phase)

    def submit(self, body):
        try:
            return super().submit(body)
        except server.EnvironmentFault:
            if self.final is None or self.final['reason'] != 'agent_finished' or not self.adapter.policy_failed:
                raise
            reply = self.observe()
            self.requests[body['request_id']] = (copy.deepcopy(body), server.compress_response(reply))
            return reply


if __name__ == '__main__':
    server.Game = PolicyGame
    server.Handler = PolicyHandler
    server.main()
