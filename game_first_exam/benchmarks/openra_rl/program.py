"""Exercise the pinned upstream OpenRA-RL environment through its native client."""

import argparse
import asyncio
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

from instance_schema import GROUPS, SOURCE_COMMIT, validate


async def probe(url):
    from openra_env.client import OpenRAEnv
    from openra_env.models import ActionType, CommandModel, OpenRAAction

    async with asyncio.timeout(120), OpenRAEnv(base_url=url, message_timeout_s=90.0) as env:
        result = await env.reset()
        if result.done:
            raise RuntimeError("OpenRA ended during reset")
        result = await env.step(OpenRAAction(commands=[]))
        initial = result.observation
        if result.done or initial.map_info.width <= 0 or initial.map_info.height <= 0:
            raise RuntimeError("OpenRA-RL did not start a live map")
        mcv = next((unit for unit in initial.units if unit.type == "mcv"), None)
        if mcv is None or any(building.type == "fact" for building in initial.buildings):
            raise RuntimeError("expected an undeployed MCV on the native skirmish map")

        result = await env.step(OpenRAAction(commands=[
            CommandModel(action=ActionType.DEPLOY, actor_id=mcv.actor_id),
        ]))
        noop = OpenRAAction(commands=[CommandModel(action=ActionType.NO_OP)])
        while True:
            obs = result.observation
            if result.done:
                raise RuntimeError(f"OpenRA-RL ended before MCV deployment was verified: {obs.result!r}")
            yard = next((building for building in obs.buildings if building.type == "fact"), None)
            if yard is not None:
                break
            result = await env.step(noop)

        if obs.tick <= initial.tick:
            raise RuntimeError("OpenRA-RL did not advance its native game clock")
        return {
            "source_commit": SOURCE_COMMIT,
            "map": obs.map_info.map_name,
            "map_size": [obs.map_info.width, obs.map_info.height],
            "initial_tick": initial.tick,
            "tick": obs.tick,
            "mcv_actor_id": mcv.actor_id,
            "construction_yard_actor_id": yard.actor_id,
            "last_native_reward": result.reward,
            "done": result.done,
            "result": obs.result,
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--instance", required=True, type=Path)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    validate(json.loads(args.instance.read_text(encoding="utf-8")))
    print(json.dumps(asyncio.run(probe(args.url)), allow_nan=False))


@contextmanager
def watchdog(seconds):
    """Interrupt a blocked native call in the Linux simulator's main thread."""
    def expired(*_):
        raise RuntimeError("OpenRA engine watchdog expired")

    previous = signal.signal(signal.SIGALRM, expired)
    try:
        signal.setitimer(signal.ITIMER_REAL, seconds)
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


@contextmanager
def seeded_engine(seed):
    # One match at a time in this simulator. The engine reads this at process launch.
    previous = os.environ.get("OPENRA_EXAM_SEED")
    os.environ["OPENRA_EXAM_SEED"] = str(seed)
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop("OPENRA_EXAM_SEED", None)
        else:
            os.environ["OPENRA_EXAM_SEED"] = previous


def step_or_terminal(game, action, previous_tick):
    """A match can end while a controller is deciding in real time.

    The pinned gRPC reader stops after caching the terminal frame. In this
    case step() cannot wait for a *later* tick. Only recover the actual native
    result, never a nonterminal snapshot or a guessed score. The original
    deadline, tick limit and replay checks still apply in both modes.
    """
    try:
        return game.step(action)
    except ConnectionError:
        frame = asyncio.run_coroutine_threadsafe(game._bridge.observe(), game._loop).result(timeout=5)
        if (frame is None or not frame.done or frame.tick < previous_tick
                or frame.result not in ("win", "lose", "draw")):
            raise
        from openra_env.server.bridge_client import observation_to_dict
        raw = observation_to_dict(frame)
        reward, vector = game._reward_fn.compute_all(raw)
        return game._build_observation(raw, reward, vector)


def play(game, obs, cfg, connect, started):
    from openra_env.models import OpenRAAction
    from openra_rl_util.rubrics import compute_game_metrics

    deadline = started + cfg["max_wall_time_s"]
    if (obs.done or obs.map_info.map_name != "Singles" or not any(u.type == "mcv" for u in obs.units)
            or obs.tick > cfg["max_ticks"] or time.monotonic() > deadline):
        raise RuntimeError("Missing playable OpenRA initial observation")
    with connect() as call:
        while not obs.done and obs.tick < cfg["max_ticks"] and time.monotonic() < deadline:
            try:
                commands = call("act", obs.model_dump(mode="json"))
            except TimeoutError:
                return {"invalid": True, "ticks": obs.tick, "failure": "callback_timeout"}
            try:
                action = OpenRAAction(commands=commands)
            except ValueError:
                return {"invalid": True, "ticks": obs.tick, "failure": "invalid_reply"}
            if time.monotonic() >= deadline:
                break
            next_obs = step_or_terminal(game, action, obs.tick)
            if next_obs.tick > cfg["max_ticks"] or time.monotonic() > deadline:
                break
            obs = next_obs
    if obs.done:
        if obs.result not in ("win", "lose", "draw"):
            raise RuntimeError(f"Missing native game outcome: {obs.result!r}")
        return compute_game_metrics(obs)
    return dict(compute_game_metrics(obs), result="timeout", win=False)


def run_match(config, group, seed, cfg, connect, evidence):
    from openra_env.server.openra_environment import OpenRAEnvironment
    from openra_env.models import OpenRAAction
    from match_evidence import check_lobby, check_replay, replay_path

    game = OpenRAEnvironment(config=config)
    try:
        directory = game._get_replay_dir()
        before = set(directory.rglob("*.orarep"))
        with seeded_engine(seed):
            initial = game.reset(seed=seed)
        started = time.monotonic()
        if initial.done:
            raise RuntimeError("Game ended during reset")
        # Start the stream so the game leaves the reset placeholder and flushes its lobby.
        first = game.step(OpenRAAction(commands=[]))
        while True:
            recordings = set(game._get_replay_dir().rglob("*.orarep")) - before
            if len(recordings) == 1:
                recording, = recordings
                with recording.open("rb") as stream:
                    header = stream.read(65536)
                if b"\nGlobalSettings:\n" in header:
                    check_lobby(header, group, seed)
                    break
            if len(recordings) > 1 or time.monotonic() - started >= 5:
                raise RuntimeError("Expected one new OpenRA replay lobby")
            time.sleep(0.05)
        metrics = play(game, first, cfg, connect, started)
    finally:
        game.close()
    digest = check_replay(recording, group, seed, metrics.get("result"))
    shutil.copyfile(recording, replay_path(evidence, group, seed))
    return dict(group=group, seed=seed, replay_sha256=digest, **metrics)


def run(cfg, connect, evidence):
    from grpc import RpcError
    from openra_env.config import load_config

    for group in cfg["groups"]:
        config = load_config(cli_overrides={
            "game": {"map_name": cfg["map"], "max_ticks": cfg["max_ticks"],
                     "max_wall_time_s": cfg["max_wall_time_s"], "record_replays": True},
            "opponent": {"bot_type": group, "ai_slot": "Multi0"},
            "planning": {"enabled": False}, "agent": {"bench_upload": False},
        })
        for seed in cfg["seeds"]:
            for attempt in (1, 2):
                try:
                    with watchdog(cfg["max_wall_time_s"] + 120):
                        row = run_match(config, group, seed, cfg, connect, evidence)
                except (OSError, ValueError, RuntimeError, RpcError, asyncio.CancelledError) as exc:
                    print(f"OpenRA {group} seed={seed} attempt={attempt}: {exc!r}", file=sys.stderr, flush=True)
                    if attempt == 2:
                        raise RuntimeError(f"Unverified OpenRA match: {group}/{seed}") from exc
                    continue
                yield row
                break


video_fps = 15


def replay_frames(evidence):
    """Play a short native preview for each opponent. Keep the complete .orarep files."""
    from PIL import ImageGrab
    if not any((Path.home() / ".config/openra/Content/ra/v2").glob("*.mix")):
        raise RuntimeError("OpenRA viewer content unavailable; see .orarep artifacts")
    # This is a private virtual screen in the post-grade verifier. No VNC or agent access.
    display = ":97"
    env = dict(os.environ, DISPLAY=display, SDL_AUDIODRIVER="dummy", LIBGL_ALWAYS_SOFTWARE="1")
    xvfb = subprocess.Popen(["Xvfb", display, "-screen", "0", "1024x768x24", "-nolisten", "tcp"])
    try:
        deadline = time.monotonic() + 5
        while not Path("/tmp/.X11-unix/X97").exists():
            if xvfb.poll() is not None or time.monotonic() >= deadline:
                raise RuntimeError("OpenRA replay display unavailable")
            time.sleep(0.05)
        for group in GROUPS:
            path = max(evidence.glob(f"{group}-*.orarep"), key=lambda p: p.stat().st_size, default=None)
            if path is None:
                continue
            player = subprocess.Popen([
                "dotnet", "/opt/openra/bin/OpenRA.dll", "Engine.EngineDir=/opt/openra",
                "Game.Mod=ra", "Game.Platform=Default", "Graphics.Mode=Windowed",
                "Graphics.WindowedSize=1024,768", "Graphics.UIScale=1", "Graphics.VSync=False",
                "Graphics.DisableGLDebugMessageCallback=True", "Graphics.ViewportDistance=Medium",
                "Sound.Mute=True", f"Launch.Replay={path.resolve()}",
            ], env=env, stdout=subprocess.DEVNULL)
            try:
                start = time.monotonic()
                for i in range(20 * video_fps):
                    if player.poll() is not None:
                        break
                    time.sleep(max(0, start + 5 + i / video_fps - time.monotonic()))
                    frame = ImageGrab.grab(xdisplay=display).convert("RGB")
                    if frame.getbbox():
                        yield frame
            finally:
                stop_viewer(player)
    finally:
        stop_viewer(xvfb)


def stop_viewer(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=3)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


if __name__ == "__main__":
    main()
