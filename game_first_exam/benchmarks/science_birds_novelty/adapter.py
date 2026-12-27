"""Use the released Science Birds Novelty game and official GPI Python client."""

import argparse
from contextlib import contextmanager
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import os
import signal
import subprocess
from time import monotonic, sleep

from instance_schema import CLIENT_SHA256, validate


class _ClientSocket(socket.socket):
    def recv(self, size, flags=0):
        data = super().recv(size, flags)
        if not data:
            raise ConnectionError("native Science Birds GPI closed the connection")
        return data


@contextmanager
def native_session(instance, client_path: Path, host: str, port: int):
    validate(instance)
    if hashlib.sha256(client_path.read_bytes()).hexdigest() != CLIENT_SHA256:
        raise ValueError("expected agent_client.py from the pinned upstream commit")
    spec = importlib.util.spec_from_file_location("science_birds_agent_client", client_path)
    if spec is None or spec.loader is None:
        raise ValueError("Science Birds client must be a Python source file")
    native = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(native)
    client = native.AgentClient(host, port, native.PlayingMode[instance["mode"].upper()])
    # The upstream read loop has no EOF guard. Keep the wire protocol and make EOF terminal.
    client.server_socket.close()
    with _ClientSocket(socket.AF_INET, socket.SOCK_STREAM) as connection:
        connection.settimeout(30)
        client.server_socket = connection
        client.connect_to_server()
        yield client


def _ready_for_new_set(client, deadline):
    # Unity can still be loading after the Java listener accepts the connection.
    # Only the initial handshake may use the remainder of the startup budget.
    conn = client.server_socket
    previous = conn.gettimeout()
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise TimeoutError("GPI startup deadline expired")
    try:
        conn.settimeout(remaining)
        return client.ready_for_new_set()
    finally:
        conn.settimeout(previous)


def read_scene(client):
    """Reject blank GPI placeholders, allowing a short delay for Unity's first render."""
    import numpy as np

    for attempt in range(12):
        image = client.do_screenshot()
        if image.shape != (480, 640, 3) or image.dtype != np.uint8:
            raise RuntimeError("unexpected native Science Birds screenshot")
        # Test spatial variation within channels. A flat coloured frame also fails.
        if np.ptp(image, axis=(0, 1)).max() >= 16:
            return image
        if attempt < 11:
            sleep(0.25)
    raise RuntimeError("Science Birds returned a blank scene. Check Unity rendering and Xvfb.")


def probe(instance, client_path, host, port):
    validate(instance)
    if instance["mode"] != "competition":
        raise ValueError("the connectivity probe uses the native competition handshake")
    with native_session(instance, client_path, host, port) as client:
        client.configure(1)
        level = 0
        deadline = monotonic() + 30
        while monotonic() < deadline:
            state = client.get_game_state().name
            if state == "PLAYING" and level > 0:
                break
            if state in ("NEWTRIAL", "NEWTRAININGSET", "NEWTESTSET", "RESUMETRAINING"):
                client.ready_for_new_set()
            elif state in ("MAIN_MENU", "EPISODE_MENU", "LEVEL_SELECTION"):
                level = client.load_next_available_level()
            elif state in ("WON", "LOST", "EVALUATION_TERMINATED", "REQUESTNOVELTYLIKELIHOOD"):
                raise RuntimeError(f"expected a live Science Birds level, got {state}")
            sleep(0.25)
        else:
            raise RuntimeError("timed out waiting for a live Science Birds level")
        screenshot = read_scene(client)
        return {
            "level": level,
            "native_state": state,
            "native_level_score": client.get_current_score(),
            "screenshot_shape": list(screenshot.shape),
        }


class Adapter:
    """One frozen level per fresh GPI process. Never advance to the next level."""

    def __init__(self, instance, assets=None):
        from instance_schema import BASE_LEVEL, LEVELS
        validate(instance)
        self.level = instance["env_id"]
        root = Path("/opt/science-birds/linux")
        config = root / "config.xml"
        xml = config.read_text()
        if BASE_LEVEL not in xml or not (root / LEVELS[self.level]).is_file():
            raise RuntimeError("missing frozen competition level")
        config.write_text(xml.replace(BASE_LEVEL, LEVELS[self.level], 1))
        self.process = None
        self.session = None
        self.original = (config, xml)
        try:
            self.process = subprocess.Popen(
                ["xvfb-run", "-a", "-s", "-screen 0 1024x768x24",
                 "java", "-cp", "game_playing_interface.jar:.", "ExamServer"],
                cwd=root, start_new_session=True, stdout=subprocess.DEVNULL,
            )
            deadline = monotonic() + 90
            while not any(":07D4 " in line and " 0A " in line for path in ("/proc/net/tcp", "/proc/net/tcp6")
                          for line in Path(path).read_text().splitlines()):
                if self.process.poll() is not None or monotonic() > deadline:
                    raise RuntimeError("GPI did not start")
                sleep(.25)
            session = native_session(instance["native"], root.parent / "agent_client.py", "127.0.0.1", 2004)
            self.client = session.__enter__()
            self.session = session
            self.client.configure(1)
            loaded = False
            while monotonic() < deadline:
                state = self.client.get_game_state().name
                if state == "PLAYING" and loaded:
                    break
                if state in ("NEWTRIAL", "NEWTRAININGSET", "NEWTESTSET"):
                    _ready_for_new_set(self.client, deadline)
                elif not loaded and state in ("MAIN_MENU", "EPISODE_MENU", "LEVEL_SELECTION"):
                    loaded = self.client.load_next_available_level() > 0
                sleep(.25)
            else:
                raise RuntimeError("level did not start")
            self.state = state
            self.score = self.client.get_current_score()
            self.image = read_scene(self.client)
            self.shots = []
        except BaseException:
            self.close()
            raise

    def spec(self):
        from instance_schema import CAPABILITIES
        return {"adapter_version": "1.0.0", "capabilities": dict(CAPABILITIES),
                "action_schema": {"type": "string", "pattern": "[0-9]{1,3} [0-9]{1,3} [0-9]{1,4}",
                                  "max_length": 12},
                "actions": "GPI Cartesian release x y and tap delay in milliseconds."}

    def observe(self):
        from encoding import png
        return {**self.metrics(), "image_png_base64": png(self.image)}

    def _post_shot_state(self, fired):
        # GPI may acknowledge a shot before Unity publishes the final win/loss.
        # PLAYING is also correct between birds, so the wait must be bounded.
        deadline = monotonic() + 2.0
        while True:
            state = self.client.get_game_state().name
            if state == "REQUESTNOVELTYLIKELIHOOD":
                self.client.report_novelty_likelihood(.5, .5, [], 0, "")
                state = self.client.get_game_state().name
            if state in ("WON", "LOST"):
                return state
            if state != "PLAYING":
                raise RuntimeError("unexpected GPI state: " + state)
            remaining = deadline - monotonic()
            if not fired or remaining <= 0:
                return state
            sleep(min(.1, remaining))

    def step(self, action):
        from contracts import Transition
        x, y, delay = map(int, action.split())
        before = self.score
        self.shots.append(action)
        fired = x < self.image.shape[1] and y < self.image.shape[0]
        if fired:
            self.client.shoot(x, y, 0, delay, False)
        self.state = self._post_shot_state(fired)
        self.score = self.client.get_current_score()
        self.image = read_scene(self.client)
        return Transition(float(self.score - before), terminated=self.state != "PLAYING")

    def success(self):
        return self.state == "WON"

    def metrics(self):
        return {"native_state": self.state, "native_level_score": self.score, "shots": len(self.shots)}

    def fingerprint(self):
        from encoding import state_hash
        # Unity renders animated frames even between requests.
        return state_hash([self.level, self.shots, self.metrics()])

    video_fps = 2

    def frame(self):
        return self.image

    def close(self):
        self.original[0].write_text(self.original[1])
        if self.session is not None:
            self.session.__exit__(None, None, None)
        if self.process is not None and self.process.poll() is None:
            os.killpg(self.process.pid, signal.SIGTERM)
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(self.process.pid, signal.SIGKILL)
                self.process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance", type=Path, required=True)
    parser.add_argument("--client", type=Path, required=True)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=2004)
    args = parser.parse_args()
    instance = json.loads(args.instance.read_text(encoding="utf-8"))
    print(json.dumps(probe(instance, args.client.resolve(strict=True), args.host, args.port)))


if __name__ == "__main__":
    main()
