"""Optional helpers for the single-input GameClient canvas protocol."""
import base64
import json


def validate_action(action: dict, width: int, height: int) -> dict:
    """Check this template's five actions before submission. The game checks them again."""
    if not isinstance(action, dict):
        raise ValueError("expected one GUI action")
    kind = action.get("type")
    if kind in ("click", "move") and action.keys() == {"type", "x", "y"}:
        x, y = action["x"], action["y"]
        if type(x) is int and type(y) is int and 0 <= x < width and 0 <= y < height:
            return action
    elif kind == "key" and action.keys() == {"type", "key"}:
        if action["key"] in ("Return", "space", "Left", "Right", "Up", "Down", "BackSpace"):
            return action
    elif kind == "type" and action.keys() == {"type", "text"}:
        text = action["text"]
        if isinstance(text, str) and 1 <= len(text) <= 60 and text.isascii() and text.isprintable():
            return action
    elif kind == "wait" and action.keys() == {"type", "seconds"}:
        seconds = action["seconds"]
        if type(seconds) in (int, float) and 0 <= seconds <= 2:
            return action
    raise ValueError("invalid or unsupported GUI action")


class Screen:
    """Use public game pixels and canvas coordinates. Every action returns the next state."""

    def __init__(self, game, *, canvas=None):
        self.game = game
        self.canvas = canvas

    def observe(self) -> dict:
        return self.game.observe()

    @staticmethod
    def screenshot(state: dict) -> bytes:
        """Decode exactly the supplied observation, without taking another frame."""
        png = base64.b64decode(state["observation"]["image_png_base64"], validate=True)
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("expected a PNG observation")
        return png

    def act(self, action: dict, state: dict, *, request_id=None) -> dict:
        if state["done"]:
            raise ValueError("episode closed")
        if self.canvas is None:
            self.canvas = self.game.spec()["canvas"]
        validate_action(action, *self.canvas)
        wire = json.dumps(action, separators=(",", ":"), allow_nan=False)
        return self.game.step(wire, expected_step=state["step"], request_id=request_id)

    def click(self, x, y, *, state, request_id=None):
        return self.act(dict(type="click", x=x, y=y), state, request_id=request_id)

    def move(self, x, y, *, state, request_id=None):
        return self.act(dict(type="move", x=x, y=y), state, request_id=request_id)

    def press(self, key, *, state, request_id=None):
        return self.act(dict(type="key", key=key), state, request_id=request_id)

    def type(self, text, *, state, request_id=None):
        return self.act(dict(type="type", text=text), state, request_id=request_id)

    def wait(self, seconds, *, state, request_id=None):
        return self.act(dict(type="wait", seconds=seconds), state, request_id=request_id)
