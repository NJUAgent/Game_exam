"""Private SMAPI-backed simulator for the Game Exam standard service."""

from __future__ import annotations

import ast
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import shutil
import socket
import subprocess
import sys
import tempfile
import time

import numpy as np

from contracts import Transition
from encoding import png, state_hash
from instance_schema import CAPABILITIES, CATALOG, initial_binding

ROOT = Path(__file__).resolve().parent
VENDOR = ROOT / "vendor"
os.environ.setdefault("STARDEW_APP_PATH", "/opt/stardew-assets/StardewModdingAPI")
sys.path.insert(0, str(VENDOR))
sys.path.insert(0, str(VENDOR / "env"))
from env.actions import ActionProxy
from env.stardew_env import StarDojo
from env.tasks import combat, crafting, exploration, farming, social
from env.tasks.utils.init_task import InitTaskProxy


TASK_CLASSES = {
    "combat": combat.Combat, "crafting": crafting.Crafting, "exploration": exploration.Exploration,
    "farming": farming.Farming, "social": social.Social,
}
PLAYER_FIELDS = ("health", "energy", "money", "location", "position", "facing_direction",
                 "time", "day", "season")
TILE_FIELDS = ("position", "object_at_tile", "terrain_at_tile", "building_info", "debris_at_tile",
               "furniture_at_tile", "npc_name")
MENU_FIELDS = ("type", "message", "dialogues")
RECIPE = r"[A-Za-z0-9][A-Za-z0-9 .()'/&!+,-]{0,75}"
OFFSET = r"-?(?:[0-9]|[12][0-9]|3[0-5])"
SLOT = r"(?:[0-9]|[12][0-9]|3[0-5])"
OPTION = r"(?:[0-9]|[1-9][0-9]|1[0-9]{2}|2[0-4][0-9]|250)"
QUANTITY = r"(?:[0-9]|[1-9][0-9]{1,2})"
ACTION_PATTERN = (
    rf"(?:move {OFFSET} {OFFSET}|use [0-3]|interact [0-3]|choose_item {SLOT}|"
    rf"choose_option {OPTION} {QUANTITY} [01]|attach_item {SLOT}|unattach_item|"
    rf"open_map|open_journal|exit_menu|wait|craft {RECIPE}|"
    r"menu_click (?:0|[1-9][0-9]{0,2}|1[01][0-9]{2}|12[0-7][0-9]) "
    r"(?:0|[1-9][0-9]?|[1-6][0-9]{2}|7[01][0-9]))"
)
ASSET_HASHES = {
    "Stardew Valley.dll": "f3e97f01d3fd2b1e6094fc8d2b59950aa6cb9d6cd1bf1b39d72d58edda8aad12",
    "StardewModdingAPI.dll": "d0d40338afce227c7c69af555d7abd4a7077a4c9cf5fe2c2a94ae685cc79d88a",
}
INIT_METHODS = {"add_item_by_name", "set_time", "warp_mine", "warp_shop", "warp", "joja_membership", "upgrade_house",
                "place_crop", "grow_crop", "build", "spawn_animal", "animal_friendship", "spawn_pet",
                "start_help_quest", "set_money", "set_health", "set_stamina"}


def file_hash(path):
    with path.open("rb") as source:
        return hashlib.sha256(source.read()).hexdigest()


def native_request(endpoint, message, timeout):
    method = message.partition("%")[0]
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
            conn.settimeout(timeout)
            conn.connect(endpoint)
            conn.sendall(message.encode("ascii"))
            chunks = bytearray()
            while not chunks.endswith(b"<EOF>"):
                data = conn.recv(65536)
                if not data:
                    raise RuntimeError("StarDojo closed its response early")
                chunks.extend(data)
                if len(chunks) > 16 * 1024 * 1024:
                    raise RuntimeError("StarDojo response exceeds the frame limit")
        response = chunks[:-5].decode("ascii")
        if response.startswith("NotReady: "):
            raise RuntimeError(f"StarDojo {method} {response}")
        return response
    except TimeoutError as exc:
        raise TimeoutError(f"StarDojo {method} timed out") from exc


UPSTREAM_LONG_REQUEST_S = 30


class NativeActions(ActionProxy):
    def __init__(self, endpoint):
        self.endpoint = endpoint

    def _post_message(self, message, print_message=True):
        method = message.partition("%")[0]
        long_request = method.startswith(("move_", "observe")) or method == "get_surroundings"
        reply = native_request(self.endpoint, message, UPSTREAM_LONG_REQUEST_S if long_request else 8)
        # The native request already advanced the character. Only an explicit False
        # result should trigger the upstream adjacent-tile fallback.
        return None if method == "move_relative" and reply == "PathInterrupted" else reply


class NativeSetup(InitTaskProxy):
    def __init__(self, endpoint):
        self.endpoint = endpoint

    def _post_message(self, message, print_message=False):
        return native_request(self.endpoint, message, 10)


def initialize(proxy, command):
    call = ast.parse(command, mode="eval").body
    if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id not in INIT_METHODS:
        raise ValueError(f"unsupported frozen initialization command {command!r}")
    args = [ast.literal_eval(arg) for arg in call.args]
    kwargs = {arg.arg: ast.literal_eval(arg.value) for arg in call.keywords}
    getattr(proxy, call.func.id)(*args, **kwargs)


def installed_assets(source, destination):
    for name, expected in ASSET_HASHES.items():
        if file_hash(source / name) != expected:
            raise ValueError(f"unexpected game asset version: {name}")
    destination.mkdir()
    # Read-only assets are shared. The game config, mods, mmap and saves are private per episode.
    for path in source.iterdir():
        if path.name != "Mods" and not path.name.startswith("shared_memory_"):
            (destination / path.name).symlink_to(path, target_is_directory=path.is_dir())
    if not (destination / "Content" / "Data").is_dir():
        raise ValueError("incomplete Stardew Valley installation")


def pick_fields(source, names):
    return {name: source[name] for name in names if name in source}


def public_observation(raw, image):
    view = pick_fields(raw, PLAYER_FIELDS)
    view["inventory"] = [pick_fields(item, ("Name", "Quantity")) for item in raw["inventory"]]
    view["chosen_item"] = pick_fields(raw["chosen_item"], ("index", "currentitem"))
    tiles = []
    for tile in raw["surroundings"]:
        visible = pick_fields(tile, TILE_FIELDS)
        crop = (tile.get("crop_at_tile") or {}).get("seed_name")
        if crop:
            visible["crop_at_tile"] = {"seed_name": crop}
        tiles.append(visible)
    view["surroundings"] = tiles
    menu = raw["current_menu"]
    view["current_menu"] = pick_fields(menu, MENU_FIELDS)
    for key, fields in (("responses", ("responseText",)), ("shopmenudata", ("name", "price")),
                        ("animalsmenudata", ("name", "price")), ("itemsinchest", ("Name", "Quantity"))):
        if menu.get(key) is not None:
            view["current_menu"][key] = [pick_fields(item, fields) for item in menu[key]]
    view["image_png_base64"] = image
    return view


class Adapter:
    def __init__(self, instance, assets=None):
        self.instance = instance
        self.entry = CATALOG[instance["env_id"]]
        self.temp = tempfile.TemporaryDirectory(prefix="stardojo-")
        self.process = None
        self._log = None
        self.steps = 0
        self.verdict = {"completed": False, "quantity": 0}
        try:
            self._open()
        except BaseException:
            self.close()
            raise

    def _open(self):
        work = Path(self.temp.name)
        source = Path(os.environ.get("STARDOJO_ASSETS", "/opt/stardew-assets")).resolve()
        game = work / "game"
        installed_assets(source, game)
        source_mod = Path(os.environ.get("STARDOJO_MOD", str(source / "Mods/StarDojoMod"))).resolve()
        if not (source_mod / "StardojoMod.dll").is_file():
            raise ValueError("StarDojoMod is missing")
        manifest = json.loads((source_mod / "manifest.json").read_text(encoding="utf-8-sig"))
        if manifest.get("Version") != self.instance["engine_versions"]["stardojomod"]:
            raise ValueError("StarDojoMod version mismatch. Rebuild the assets for this suite.")
        mod = work / "mods" / "StarDojoMod"
        shutil.copytree(source_mod, mod, ignore=shutil.ignore_patterns("MyModLog.txt", "game_data.json"))
        config = work / "config"
        saves = config / "StardewValley" / "Saves"
        saves.mkdir(parents=True)
        native_save = VENDOR / "env/tasks/saves" / self.entry["save"]
        save = next(native_save.glob("StarDojo_*"))
        for file, expected in self.entry["save_sha256"].items():
            if file_hash(save / file) != expected:
                raise ValueError("frozen StarDojo save hash mismatch")
        shutil.copytree(save, saves / save.name)
        output = Path(os.environ.get("STARDOJO_LOG_DIR", "/data"))
        output.mkdir(parents=True, exist_ok=True)
        # All native log writers use the mod directory. Keep their output after episode cleanup.
        mod_log = output.resolve() / "stardojo-mod.log"
        mod_log.write_text("")
        (mod / "MyModLog.txt").symlink_to(mod_log)
        self._log = (output / "stardojo-game.log").open("w+b")
        native_socket = str(work / "native.sock")
        env = dict(os.environ, STARDOJO_NATIVE_SOCKET=native_socket, XDG_CONFIG_HOME=str(config), XDG_CACHE_HOME=str(work / "cache"),
                   XDG_DATA_HOME=str(work / "data"), SDL_AUDIODRIVER="dummy", ALSOFT_DRIVERS="null",
                   LIBGL_ALWAYS_SOFTWARE="1", STARDOJO_MMAP_DIR=str(work))
        # Copy the apphost so it resolves dependencies and shared memory in the episode directory.
        launcher = game / "StardewModdingAPI"
        launcher.unlink()
        shutil.copy2(source / launcher.name, launcher)
        self.process = subprocess.Popen(
            ["xvfb-run", "-a", "-s", "-screen 0 1280x720x24 -nolisten tcp",
             str(launcher), "--mods-path", str(mod.parent), "--port-id", "10783"],
            cwd=game, env=env, stdin=subprocess.DEVNULL, stdout=self._log, stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        self._wait_ready(Path(native_socket))
        self.native = NativeActions(native_socket)
        self.setup = NativeSetup(native_socket)
        task = self.entry
        self.task = TASK_CLASSES[task["family"]](task["name"], task["object"], task["quantity"], task["tool"],
                                                task["save"], task["init_commands"], task["evaluator"],
                                                task["difficulty"])
        self.game = StarDojo(port=10783, new_game=False)
        self.game.action_proxy = self.native
        self.setup.load_game_record(save.name)
        self._observe_until_ready()
        for command in task["init_commands"] or ():
            initialize(self.setup, command)
            time.sleep(1)
        self.native._post_message("pause_after_warp")
        self._capture_stable()
        self.task.evaluate(self._raw, self.setup)
        self._fingerprint = initial_binding(task, self.instance["engine_versions"])

    def _wait_ready(self, native_socket):
        # Cold starts on shared disks can exceed a minute. This precedes both episode clocks.
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError(f"SMAPI exited with {self.process.returncode}")
            with open(self._log.name, "rb") as log:
                ready = b"Type 'help' for help" in log.read(100000)
            if ready and native_socket.is_socket():
                return
            time.sleep(.2)
        raise TimeoutError("SMAPI did not reach the title screen")

    def _observe_until_ready(self):
        deadline = time.monotonic() + UPSTREAM_LONG_REQUEST_S
        while time.monotonic() < deadline:
            try:
                self._capture()
                return
            except (json.JSONDecodeError, KeyError, ValueError, TimeoutError):
                time.sleep(.3)
        raise TimeoutError("StarDojo could not capture the first frame of the saved world")

    def _capture(self):
        obs = json.loads(self.native.observe())
        screenshot = obs["ScreenShot"]
        if not isinstance(screenshot, str) or not screenshot:
            raise ValueError("StarDojo has not captured a frame yet")
        shape = obs["MetaData"]["ViewportSize"]
        frame = np.frombuffer(base64.b64decode(screenshot), dtype=np.uint8).reshape(shape[1], shape[0], 4)
        self._frame = np.ascontiguousarray(frame[:, :, :3])
        obs["ScreenShot"] = frame
        position = obs["Player"]["Position"]
        obs["Player"]["Position"] = [position["X"], position["Y"]]
        self._raw = self.game.obs_preprocess(obs, 3, 3)
        self._raw["Progression"] = obs["Progression"]
        self._raw["CurrentMenuData"] = obs["CurrentMenuData"]
        self._observation = public_observation(self._raw, png(self._frame))

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": CAPABILITIES,
                "action_schema": {"type": "string", "pattern": ACTION_PATTERN, "max_length": 96},
                "observation_profile": self.instance["observation_profile"]}

    def observe(self):
        return self._observation

    def step(self, action):
        if not re.fullmatch(ACTION_PATTERN, action):
            raise ValueError("invalid StarDojo action")
        name, _, args = action.partition(" ")
        menu = self._raw["current_menu"]
        sleep = (name == "choose_option" and int(args.split()[0]) == 1
                 and any("go to sleep" in line.lower() for line in menu.get("dialogues") or ()))
        day = self._raw["day"], self._raw["season"]
        self.native.resume_game()
        if name == "choose_option":
            # A bed prompt is observable while its opening animation still blocks input.
            time.sleep(1.45 if sleep else .45)
        if name == "craft":
            self.native._post_message(f"craft%{args}")
        elif name == "menu_click":
            x, y = args.split()
            self.native._post_message(f"menu_click%{x}%{y}")
        elif name == "open_journal":
            self.native._post_message("open_journal")
        elif name == "wait":
            time.sleep(.75)
        elif name == "move" and menu["type"] != "No Menu":
            # Do not try adjacent paths while an open menu blocks movement.
            pass
        else:
            methods = {"move": self.native.move, "use": self.native.use, "interact": self.native.interact,
                       "choose_item": self.native.choose_item, "choose_option": self.native.choose_option,
                       "attach_item": self.native.attach_item, "unattach_item": self.native.unattach_item,
                       "open_map": self.native.open_map, "exit_menu": self.native.exit_menu}
            methods[name](*map(int, args.split()))
        if sleep:
            self._settle_transition(("day", "season"), day)
        elif name == "menu_click" and menu["type"] == "MineElevatorMenu":
            self._settle_transition(("location", "position"),
                                    (self._raw["location"], self._raw["position"]))
        else:
            time.sleep(.25)
        self.native._post_message("pause_after_warp")
        self._capture_stable()
        self.steps += 1
        self.verdict = self.task.evaluate(self._raw, self.setup)
        self._fingerprint = state_hash({key: self._raw[key] for key in
                                        ("player", "gamestate", "Progression", "farm", "surroundingsdata")})
        return Transition(float(self.success()), terminated=self.success())

    def _capture_stable(self):
        for attempt in range(6):
            try:
                self._capture()
                return
            except (json.JSONDecodeError, KeyError, ValueError):
                if attempt == 5:
                    raise
                time.sleep(.25)

    def _settle_transition(self, fields, previous):
        for _ in range(16):
            time.sleep(.4)
            try:
                self._capture()
            except (json.JSONDecodeError, KeyError, ValueError):
                continue
            if tuple(self._raw[field] for field in fields) != previous:
                return
        # A cancelled selection or a click outside a floor button can leave the state unchanged.

    def frame(self):
        return self._frame

    def metrics(self):
        return {"success": int(self.success()), "native_quantity": self.verdict["quantity"], "native_steps": self.steps}

    def success(self):
        return bool(self.verdict["completed"])

    def fingerprint(self):
        return self._fingerprint

    def close(self):
        if self.process is not None and self.process.poll() is None:
            try:
                os.killpg(self.process.pid, signal.SIGTERM)
                self.process.wait(4)
            except subprocess.TimeoutExpired:
                os.killpg(self.process.pid, signal.SIGKILL)
                self.process.wait()
            except ProcessLookupError:
                self.process.wait()
        if self._log is not None:
            self._log.close()
        self.temp.cleanup()
