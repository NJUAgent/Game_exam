"""Install a game-tick clock and passive diagnostics in the pinned FLE engine.

Keep native verification, dynamic achievements, reward and stop conditions.
The unmodified sleep uses wall time and can sample far less than 60 game seconds.
"""
from importlib.util import find_spec
import os
from pathlib import Path


def instrument(path, *changes):
    source = path.read_text()
    for old, new in changes:
        if source.count(old) != 1:
            raise RuntimeError(f"Unexpected FLE source in {path}: {old!r}")
        source = source.replace(old, new)
    if path.suffix == ".py":
        compile(source, str(path), "exec")
    path.write_text(source)


CLOCK = """
-- FLE owns on_tick. The pinned tools use nth-tick intervals 5, 15 and 60.
-- Take the same stats at the exact boundary even if the host wakes up late.
script.on_nth_tick(1, function(event)
    if storage.exam_stop_tick and event.tick == storage.exam_stop_tick then
        storage.exam_snapshot = storage.actions.production_stats(1)
        storage.exam_stop_tick = nil
    end
end)
"""

START_STOP = """storage.actions.production_stats = function(player, exam_window)
    if exam_window == 3600 then
        storage.exam_snapshot = nil
        storage.exam_stop_tick = game.tick + exam_window
    elseif exam_window == -1 and storage.exam_snapshot then
        local sample = storage.exam_snapshot
        storage.exam_snapshot = nil
        return sample
    end"""

WAIT = """import time
    end_tick = before["exam_tick"] + 3600
    deadline = time.monotonic() + 90
    while int(instance.rcon_client.send_command("/sc rcon.print(game.tick)")) <= end_tick:
        if time.monotonic() > deadline:
            raise RuntimeError("Stalled Factorio holdout clock")
        time.sleep(0.1)
    after = instance.first_namespace._get_production_stats(-1)
    if after["exam_tick"] != end_tick:
        raise RuntimeError(f"Expected tick {end_tick}, got {after['exam_tick']}")
    post_flows = ProductionFlows.from_dict(after)"""


def install_deadline():
    """Run in the pinned single-threaded bridge. A timed-out Future cannot stop its worker."""
    import signal
    from functools import wraps
    from threading import current_thread, main_thread
    from factorio_rcon import RCONClient
    from fle.env import FactorioInstance

    # Do not let FLE's normal Python error handling turn a deadline into a catchable
    # REPL error and continue with the next command.
    class Expired(BaseException):
        pass

    send = RCONClient.send_commands
    busy = False

    @wraps(send)
    def guarded(client, *args, **kwargs):
        nonlocal busy
        if busy:
            raise RuntimeError("Unexpected overlapping RCON request")
        busy = True
        try:
            return send(client, *args, **kwargs)
        finally:
            busy = False

    def expire(*_):
        if busy:
            # Let the current command finish its response before leaving the REPL.
            signal.setitimer(signal.ITIMER_REAL, 0.05)
            return
        raise Expired()

    def evaluate(instance, expr, agent_idx=0, timeout=60):
        if current_thread() is not main_thread():
            raise RuntimeError("Expected FLE's single-threaded UnixHTTPServer")
        previous = signal.signal(signal.SIGALRM, expire)
        try:
            signal.setitimer(signal.ITIMER_REAL, timeout)
            return instance.namespaces[agent_idx].eval_with_timeout(expr)
        except Expired:
            # Use the original instance.eval implementation for timeout reporting.
            raise TimeoutError() from None
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous)

    RCONClient.send_commands = guarded
    FactorioInstance.eval_with_error = evaluate


def test_factory(instance, items):
    """Run once on the private bridge, after the last accepted action."""
    import json
    import re
    import time

    if not items or any(not re.fullmatch("[a-z0-9-]+", item) for item in items):
        raise ValueError("Invalid flow counter names")
    lua = Path(__file__).with_name("factory_test.lua").read_text()
    source = " ".join(line for line in lua.splitlines() if not line.lstrip().startswith("--"))
    names = ",".join(json.dumps(item) for item in items)
    send = instance.rcon_client.send_command
    answer = send("/sc storage.exam_items={" + names + "};" + source)
    if answer.strip() != "exam-started":
        raise RuntimeError(f"Cannot start final factory test: {answer}")
    deadline = time.monotonic() + 200
    while time.monotonic() < deadline:
        result = send('/sc rcon.print(storage.exam_result and helpers.table_to_json(storage.exam_result) or "pending")')
        if result.strip() != "pending":
            return json.loads(result)
        time.sleep(0.25)
    raise RuntimeError("Final factory measurement stalled")


def install():
    fle = Path(find_spec("fle").origin).parent
    # The sandbox exports an additional copy of the Lua tools for the game server.
    for folder in {Path(os.environ["FLE_TOOLS_DIR"]).resolve(), (fle / "env/tools").resolve()}:
        instrument(folder / "admin/get_production_stats/server.lua",
                   ("storage.actions.production_stats = function(player)", CLOCK + START_STOP),
                   ("output = consumption_diff,", "exam_tick = game.tick,\n        output = consumption_diff,"))

    instrument(fle / "env/utils/achievements.py",
               ("pre_flows = ProductionFlows.from_dict(\n        instance.first_namespace._get_production_stats()\n    )",
                "before = instance.first_namespace._get_production_stats(3600)\n"
                "    pre_flows = ProductionFlows.from_dict(before)"),
               ("post_flows = ProductionFlows.from_dict(\n        instance.first_namespace._get_production_stats()\n    )",
                WAIT),
               ("return result.splitlines(), result, error, achievements",
                'achievements["exam_ticks"] = after["exam_tick"] - before["exam_tick"]\n'
                "    return result.splitlines(), result, error, achievements"))

    instrument(fle / "eval/tasks/throughput_task.py",
               ("max_achieved_throughput = 0", "self.exam_windows = []\n        max_achieved_throughput = 0"),
               ('dynamic_achievements = achievements["dynamic"]',
                'if error:\n'
                '                raise RuntimeError("FLE throughput measurement failed")\n'
                '            dynamic_achievements = achievements["dynamic"]\n'
                '            self.exam_windows.append({"ticks": achievements["exam_ticks"],\n'
                '                                      "dynamic": dynamic_achievements})'))
    instrument(Path("/opt/fle/bridge_service.py"),
               ('if self.path == "/execute":',
                'if self.path == "/factory-test":\n'
                '                from window_probe import test_factory\n'
                '                self._send_json(test_factory(_instance, self._read_body()["items"]))\n'
                '            elif self.path == "/execute":'),
               ("    from fle.env import FactorioInstance",
                "    from window_probe import install_deadline\n    install_deadline()\n"
                "    from fle.env import FactorioInstance"),
               ('"reward": reward,', '"reward": reward,\n            "windows": _gym_env.task.exam_windows,'))


if __name__ == "__main__":
    install()
