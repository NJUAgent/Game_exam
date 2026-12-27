"""Check The Incredible Machine key parsing and real key dispatch in bundled Chromium."""
from pathlib import Path
import json
import re
import sys

root = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(root / "runtime"), str(root / "benchmarks/timdos")]
from adapter import ACTION_PATTERN, Adapter, _KEY_MAP, _key
from playwright.sync_api import sync_playwright


def check_keys():
    schema = Adapter.__new__(Adapter).spec()["action_schema"]
    assert schema["pattern"] == ACTION_PATTERN
    valid = re.compile(ACTION_PATTERN).fullmatch
    for action in ("press_key Down", "hold_key ArrowUp,2", "hold_key Right+Up,0.5",
                   "press_key Control+KeyA", "press_key Shift+Down", "press_key ESC",
                   "press_key Digit4", "hold_key Ctrl+ArrowLeft,1", "press_key Shift+F1"):
        assert valid(action), action
    for action in ("press_key +", "press_key ArrowDwn", "press_key +Up", "hold_key Down+,2",
                   "press_key Ctrl++a", "hold_key Key9,0.1", "hold_key Up,999999999999999999999"):
        assert not valid(action), action
    for route in (root / "tasks/timdos").glob("*-standard/solution/actions.json"):
        for action in json.loads(route.read_text()):
            assert valid(action) and len(action) <= schema["max_length"], action
    with sync_playwright() as worker:
        browser = worker.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
        page = browser.new_page()
        page.evaluate("""() => {
            window.keys = [];
            for (const type of ['keydown', 'keyup'])
                window.addEventListener(type, e => window.keys.push([e.type, e.key]));
        }""")
        handler = Adapter.__new__(Adapter)
        handler.page = page
        for direction in ("Down", "Up", "Left", "Right"):
            key = "Arrow" + direction
            for spelling in (direction, direction.upper(), key, key.lower()):
                assert _key(spelling) == key
                page.evaluate("() => window.keys = []")
                handler._act("press_key " + spelling)
                assert page.evaluate("() => window.keys") == [["keydown", key], ["keyup", key]]
        page.evaluate("() => window.keys = []")
        handler._act("hold_key Shift+Left,0")
        assert page.evaluate("() => window.keys") == [
            ["keydown", "Shift"], ["keydown", "ArrowLeft"], ["keyup", "ArrowLeft"], ["keyup", "Shift"]]
        for name in sorted(_KEY_MAP):
            assert valid("press_key " + name)
            page.keyboard.press(_key(name))
        browser.close()
    print("PASS keyboard aliases, chords, malformed inputs, reference grammar and browser dispatch", flush=True)


if __name__ == "__main__":
    check_keys()
