"""Exercise real socket closure, CPU expiry and subsequent games on the trusted test image."""
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, "/check")
import evaluate
import program
from instance_schema import NATIVE

solution = Path("/submission/solution.py")
solution.write_text('''from pathlib import Path
import socket
import time
from catan.players.basic_player import BasicPlayer


class Player(BasicPlayer):
    def __init__(self, player_id):
        assert not Path("sentinel").exists()
        Path("sentinel").touch()
        try:
            socket.socket()
        except PermissionError:
            pass
        else:
            raise AssertionError("Worker networking is enabled")
        if player_id == 0:
            time.sleep(40)
        if player_id == 2:
            until = time.process_time() + 1.5
            while time.process_time() < until:
                pass
        super().__init__(player_id)
''')
solution.chmod(0o444)
worker = subprocess.Popen([sys.executable, "-B", "/check/worker.py"])
try:
    for _ in range(150):
        if Path("/channel/worker.sock").exists():
            break
        time.sleep(0.02)
    # Shorten the first reply deadline in CI only. The next game must begin before sleep finishes.
    seconds = evaluate.CALLBACK_SECONDS
    assert seconds == 30
    evaluate.CALLBACK_SECONDS = 3
    games = program.run(NATIVE, evaluate.connect, Path("/evidence"))
    first = next(games)
    assert first["failure"] == "callback_timeout", first
    evaluate.CALLBACK_SECONDS = seconds
    started = time.monotonic()
    second = next(games)
    assert not second.get("invalid") and time.monotonic() - started < 25, second
    third = next(games)
    assert third["failure"] == "invalid_init", third
    fourth = next(games)
    assert not fourth.get("invalid"), fourth
    games.close()
    for _ in range(100):
        if not list(Path("/scratch").iterdir()):
            break
        time.sleep(0.05)
    assert not list(Path("/scratch").iterdir())
    print("Offline SDK, wall timeout, CPU limit, scratch cleanup and recovery verified")
finally:
    worker.terminate()
    worker.wait(timeout=10)
