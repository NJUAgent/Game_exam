"""Public transport for long UTF-8 CE designs."""
import base64
import hashlib
from game_client import GameClient


class SpaceChem(GameClient):
    def simulate(self, text):
        raw = text.encode()
        if not 0 < len(raw) <= 65536:
            raise ValueError('Design must occupy 1 to 65536 bytes')
        response = self.observe()
        for i in range(0, len(raw), 1800):
            if response['done']:
                return response
            part = base64.b64encode(raw[i:i+1800]).decode()
            response = self.step(('append:' if i else 'begin:') + part, response['step'])
        if response['done']:
            return response
        return self.step('run:' + hashlib.sha256(raw).hexdigest(), response['step'])
