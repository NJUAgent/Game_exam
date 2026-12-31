"""Protocol for native desktop games with an independent game clock."""
import json
import urllib.error
from game_client import GameClient as BaseClient
from service_connection import NotReady


class GameClient(BaseClient):
    def __init__(self, url=None, **options):
        options.setdefault('request_timeout', 680)
        super().__init__(url, **options)

    def _probe(self, url, remaining):
        try:
            with self.opener.open(url + '/spec', timeout=min(remaining, 10)) as response:
                spec = json.load(response)
        except urllib.error.HTTPError as exc:
            exc.close()
            raise ValueError('external host unavailable') from exc
        except (TimeoutError, ConnectionError, urllib.error.URLError) as exc:
            raise NotReady('waiting for external sim') from exc
        if spec.get('protocol') != 'game-realtime/external-1.0':
            raise ValueError('wrong protocol')
        return spec
