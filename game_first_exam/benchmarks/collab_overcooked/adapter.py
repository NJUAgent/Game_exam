"""Run the two private planners and account for committed native joint actions."""
from contextlib import ExitStack
from functools import wraps
import hashlib
import json
import os
from pathlib import Path
import random
import runpy
import signal
import socket
import sys
import time

from config_schema import ADAPTER_VERSION
from contracts import Transition
from instance_schema import CAPABILITIES
from wire import receive, send

ROLES = ("Chef", "Assistant")


class Adapter:
    """Only the trusted joint-action scheduler submits to this Game."""
    def __init__(self, instance, assets):
        from instance_schema import opening
        self.frozen = opening(instance["native"])
        self.count = 0
        self.reward = 0
        self.oven_plate_steps = []
        self.pending = None

    def spec(self):
        return {"adapter_version": ADAPTER_VERSION, "capabilities": CAPABILITIES,
                "action_schema": {"type": "string", "pattern": "[0-9a-f]{64}", "max_length": 64}}

    def observe(self):
        return {"kitchen_steps": self.count}

    def step(self, action):
        from server import digest

        invoke, code = self.pending
        self.pending = None
        if code != action:
            raise RuntimeError("Mismatched joint decision")
        self.result = invoke()
        _, reward, _, _ = self.result
        self.count += 1
        self.reward += float(reward)
        self.frozen = digest([self.frozen, action, float(reward)])
        return Transition(float(reward), terminated=bool(reward))

    def frame(self):
        # Retain the kitchen's native 10 fps recorder and pixel assets.
        return None

    def success(self):
        return self.reward > 0

    def metrics(self):
        return {"delivered": int(self.success()), "kitchen_steps": self.count,
                "oven_plate_steps": list(self.oven_plate_steps)}

    def fingerprint(self):
        return self.frozen

    def close(self):
        pass


def oven_plated(before, after, order):
    # Upstream overwrites the oven plating label with a placement. Only the
    # actual transition from an empty dish to this plated order is eligible.
    chef = after.players[0].held_object
    return (before == "dish" and chef is not None and chef.catagory == "with_dish"
            and chef.name == order and after.ml_actions[0] == "put_obj_in_utensil(oven0)")


def record_kitchen(output, stack, progress, game):
    import numpy as np
    from server import digest
    from pixel_replay import KitchenRenderer
    from kitchen_video import Recorder
    from overcooked_ai_py.mdp.overcooked_env import OvercookedEnv

    recorder = Recorder(output, fps=10)
    stack.callback(recorder.close)
    # ExitStack runs in reverse. Flush the generic episode writer first so
    # the kitchen recorder owns the final fps, frame count and error report.
    stack.callback(game.finalize, "agent_finished")
    renderer = None

    def capture(env):
        nonlocal renderer
        if recorder.error:
            return
        try:
            if renderer is None:
                renderer = KitchenRenderer(env.mdp)
            recorder.frame(np.asarray(renderer.frame(env)))
        except Exception as error:
            recorder.error = f"{type(error).__name__}: {error}"

    original_step = OvercookedEnv.step

    @wraps(original_step)
    def step(env, *args, **kwargs):
        if env.t == 0:
            capture(env)
        progress.check()
        code = digest([progress.steps, args, kwargs])

        def invoke():
            before = getattr(env.state.players[0].held_object, "name", None)
            result = original_step(env, *args, **kwargs)
            if oven_plated(before, result[0], game.instance["env_id"]):
                # The other seat records completed actions at the next observation.
                game.adapter.oven_plate_steps.append(progress.steps + 1)
            return result

        game.adapter.pending = (invoke, code)
        game.submit({"action": code, "expected_step": progress.steps, "request_id": f"joint-{progress.steps}"})
        result = game.adapter.result
        progress.steps += 1
        capture(env)
        return result

    OvercookedEnv.step = step
    stack.callback(setattr, OvercookedEnv, "step", original_step)


def episode(channels, instance, game):
    import numpy as np
    from collab import collab, modules

    progress = channels["Chef"].progress
    listeners = {}
    for role in ("Similarity",):
        path = Path("/channels") / role / "planner.sock"
        path.unlink(missing_ok=True)
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        listener.bind(str(path))
        path.chmod(0o666)
        listener.listen(1)
        listener.settimeout(int(os.environ.get("RCB_WALL_CLOCK_S", "600")) + 60)
        listeners[role] = listener

    def call(role, request):
        progress.wait_readable(listeners[role], timeout=30)
        conn, _ = listeners[role].accept()
        with conn, conn.makefile("rwb") as stream:
            conn.settimeout(3)
            send(stream, request)
            progress.wait_readable(conn, timeout=30)
            answer = receive(stream)
        if "error" in answer:
            raise RuntimeError(f"{role} inference failed: {answer['error']}")
        return answer["value"]

    def query(planner, key, proxy, **options):
        # Upstream uses map only for its interactive human UI.
        options.pop("map", None)
        data = channels[planner.name].plan(planner.instruction_head_list, planner.current_user_message["content"])
        response, tokens, updated = data
        if not isinstance(response, str) or type(tokens) is not int or tokens < 0:
            raise ValueError("Invalid role response")
        if updated is not None:
            if not isinstance(updated, str) or not planner.current_user_message["content"].startswith(updated):
                raise ValueError("Invalid retry context")
            planner.current_user_message["content"] = updated
        return response, tokens

    # Upstream compares two spoken lines only while this role answers a teammate.
    original_answer = collab.LLMAgents.answer
    def answer(agent, *args, **kwargs):
        def similar(key, proxy, first, second):
            role = "Similarity"
            result = call(role, {"op": "similar", "lines": [first, second]})
            if type(result) is not bool:
                raise ValueError("Invalid similarity result")
            return result
        previous = collab.if_two_sentence_similar_meaning
        collab.if_two_sentence_similar_meaning = similar
        try:
            return original_answer(agent, *args, **kwargs)
        finally:
            collab.if_two_sentence_similar_meaning = previous

    modules.Module.query = query
    collab.LLMAgents.answer = answer
    game_args = ["main.py", "--layout", instance["layout"], "--p0", "LLMPair", "--p1", "LLMPair",
                 "--episode", "1", "--horizon", str(instance["horizon"]), "--test_mode", "fix_task",
                 "--order", instance["order"], "--gpt_model", os.environ["MODEL"],
                 "--statistics_save_dir", "/evidence/raw"]
    sys.argv = game_args
    with ExitStack() as stack:
        stack.callback(listeners["Similarity"].close)
        record_kitchen("/data", stack, progress, game)
        random.seed(instance["seed"])
        np.random.seed(instance["seed"])
        runpy.run_path("main.py", run_name="__main__")


def run():
    from server import Game
    from offline import restrict_network
    from role_channel import KitchenCutoff, KitchenProgress, RoleChannel

    if any(Path(p).exists() for p in ("/logs/verifier", "/run/secrets/model_key", "/bench/src/prompts/reference")):
        raise RuntimeError("Unexpected private verifier material in the kitchen")
    status = Path("/status/state")
    data = Path("/data")
    spec = json.loads(Path("/srv/instance.json").read_text())
    wall = float(os.environ["RCB_WALL_CLOCK_S"])
    restrict_network(simulator=True)
    collecting = False

    def collect(*_):
        nonlocal collecting
        collecting = True
        Path("/status/collect").touch()

    signal.signal(signal.SIGUSR1, collect)
    (data / "server.pid").write_text(str(os.getpid()))
    try:
        while not Path("/status/start").exists():
            if collecting:
                raise RuntimeError("No paired kitchen was started")
            time.sleep(0.05)
        progress = KitchenProgress(wall)
        channels = {role: RoleChannel(role, Path("/channels") / role, progress) for role in ROLES}
        # The joint deadline starts with both seats. Do not interrupt an in-flight
        # joint action after it passed the original KitchenProgress check.
        game = Game.open(Adapter, spec, None, data, wall_clock=wall + 30)
        if game.final is not None:
            raise RuntimeError("Invalid kitchen")
        try:
            episode(channels, spec["native"], game)
        except KitchenCutoff as cutoff:
            Path("/evidence/cutoff").write_text(str(cutoff))
        finally:
            for channel in channels.values():
                channel.finish()
            game.close()
        raw = Path("/evidence/raw") / os.environ["MODEL"] / spec["native"]["order"]
        log, = raw.glob("experiment_*.json")
        if not game.steps or game.steps != progress.steps or not game.final["result_valid"]:
            raise RuntimeError("No valid joint trajectory")
        (data / "native.sha256").write_text(hashlib.sha256(log.read_bytes()).hexdigest())
        status.write_text("complete")
        while not collecting:
            time.sleep(0.05)
        (data / "collection.ready").touch()
    except Exception:
        status.write_text("failed")
        raise
    while True:
        signal.pause()


if __name__ == "__main__":
    run()
