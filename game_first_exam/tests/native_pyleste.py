"""Compare the adapter to a second, direct Pyleste cart in the pinned sim image."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"),
                str(ROOT / "game_first_exam/benchmarks/pyleste"), "/srv/pyleste"]
import task_conventions as tc
from adapter import Adapter
from metric_rules import validate_metrics
from PICO8 import PICO8
from Carts.Celeste import Celeste
import CelesteUtils as utils


def state(pico):
    cart = pico.game
    p = cart.get_player()
    objects = [(type(o).__name__, o.x, o.y) for o in cart.objects if o is not None]
    movement = None
    if p is not None and type(p).__name__ == "player":
        movement = (p.rem.x, p.rem.y, p.spd.x, p.spd.y, p.grace, p.djump, p.dash_time,
                    p.p_jump, p.dash_target.x, p.dash_target.y)
    tiles = [pico.mget(cart.room.x * 16 + i % 16, cart.room.y * 16 + i // 16) for i in range(256)]
    return cart.room.x, cart.room.y, tiles, objects, movement


def compare(task):
    instance = json.loads((task / "tests/instance.json").read_text())
    actions = json.loads((task / "solution/actions.json").read_text())
    native = PICO8(Celeste)
    level = instance["level_id"]
    if instance["custom_map"]:
        utils.replace_room(native, level, instance["custom_map"])
    utils.load_room(native, level)
    utils.skip_player_spawn(native)
    trace = [state(native)]
    for frame, action in enumerate(actions, 1):
        buttons = set(action.split("_"))
        mask = sum(bit for key, bit in zip(("left", "right", "up", "down", "jump", "dash"),
                                          (1, 2, 4, 8, 16, 32)) if key in buttons)
        native.set_btn_state(mask)
        native.step()
        trace.append(state(native))
    # Upstream Celeste uses module globals for p8 and g. Never interleave two carts.
    game = Adapter(instance)
    assert game.fingerprint() == instance["initial_state_sha256"]
    assert trace[0] == state(game.p8)
    total = 0
    for frame, action in enumerate(actions, 1):
        move = game.step(action)
        assert trace[frame] == state(game.p8), (task.name, frame)
        x, y, _, objects, _ = trace[frame]
        exited = x + 8 * y != level
        player = next((obj for obj in objects if obj[0] == "player"), None)
        assert move.terminated == (exited or player is None)
        assert move.reward == float(exited)
        assert not move.truncated
        total += move.reward
    assert game.success() and total == 1
    validate_metrics(dict(success=True, steps=frame, metrics=game.metrics(), terminated=True,
                          truncated=False, **{"return": total}), instance)
    print(task.name, frame, total, "exit")


if __name__ == "__main__":
    for task in tc.iter_tasks():
        if task.parent.name == "pyleste":
            compare(task)
