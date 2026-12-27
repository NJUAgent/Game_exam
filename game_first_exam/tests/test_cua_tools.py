"""Check the optional CUA tools without Harbor, Docker, a model or a display."""
import base64
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from agents.cua.tools import Screen, validate_action


class ScreenTests(unittest.TestCase):
    def setUp(self):
        self.game = Mock()
        self.game.spec.return_value = {"canvas": [700, 600]}
        self.state = {"step": 12, "done": False}
        self.screen = Screen(self.game)

    def test_screenshot_uses_only_the_selected_frame(self):
        png = b"\x89PNG\r\n\x1a\nframe"
        self.state["observation"] = {"image_png_base64": base64.b64encode(png).decode()}
        self.game.observe.return_value = self.state
        self.assertIs(self.screen.observe(), self.state)
        self.assertEqual(self.screen.screenshot(self.state), png)
        for bad in ("@@@", base64.b64encode(b"other").decode()):
            self.state["observation"]["image_png_base64"] = bad
            with self.assertRaises(ValueError):
                self.screen.screenshot(self.state)
        self.game.observe.assert_called_once_with()
        self.game.step.assert_not_called()

    def test_each_helper_sends_one_native_action_and_preserves_the_request_id(self):
        state = self.state
        for i, (fn, args, expected) in enumerate([
            (self.screen.click, (0, 599), dict(type="click", x=0, y=599)),
            (self.screen.move, (699, 0), dict(type="move", x=699, y=0)),
            (self.screen.press, ("BackSpace",), dict(type="key", key="BackSpace")),
            (self.screen.type, ('"A B"',), dict(type="type", text='"A B"')),
            (self.screen.wait, (0.5,), dict(type="wait", seconds=0.5)),
        ]):
            reply = dict(state, step=state["step"] + 1)
            self.game.step.return_value = reply
            self.assertIs(fn(*args, state=state, request_id=f"r{i}"), reply)
            self.assertEqual(self.game.step.call_count, i + 1)
            call = self.game.step.call_args
            self.assertEqual(json.loads(call.args[0]), expected)
            self.assertEqual(call.kwargs, dict(expected_step=state["step"], request_id=f"r{i}"))
            state = reply
        self.game.spec.assert_called_once_with()
        self.game.observe.assert_not_called()

    def test_different_canvas_and_uncertain_input(self):
        screen = Screen(self.game, canvas=[650, 500])
        with self.assertRaises(ValueError):
            screen.click(650, 499, state=self.state)
        action = {"type": "click", "x": 649, "y": 499}
        self.assertIs(validate_action(action, 650, 500), action)
        self.game.step.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            screen.act(action, self.state)
        self.game.step.assert_called_once()
        self.game.spec.assert_not_called()

    def test_invalid_actions_never_execute(self):
        for bad in (None, [], {}, {"type": []}, dict(type="click", x=0),
                    dict(type="move", x=700, y=0), dict(type="click", x=0, y=600),
                    dict(type="move", x=-1, y=0), dict(type="click", x=True, y=1),
                    dict(type="click", x=0, y=1.5), dict(type="key", key="Escape"),
                    dict(type="keydown", key="Left"), dict(type="type", text=""),
                    dict(type="type", text="x" * 61), dict(type="type", text="a\nb"),
                    dict(type="type", text="é"), dict(type="wait", seconds=True),
                    dict(type="wait", seconds=float("nan")), dict(type="wait", seconds=2.1),
                    dict(type="wait", seconds=1, extra=True)):
            with self.subTest(action=bad), self.assertRaises(ValueError):
                self.screen.act(bad, self.state)
        with self.assertRaisesRegex(ValueError, "closed"):
            self.screen.wait(0, state=dict(self.state, done=True))
        self.game.step.assert_not_called()


if __name__ == "__main__":
    unittest.main()
