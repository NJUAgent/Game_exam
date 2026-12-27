// Run the locally installed game's input handlers and live fixed-step loop.
import {pathToFileURL} from "node:url";
import path from "node:path";

const root = process.env.RCB_CURLING_SRC || "/opt/game";
const upstream = name => import(pathToFileURL(path.join(root, "src", name + ".js")).href);
const game = await upstream("game/state");
const {bindInput} = await upstream("game/input");
const {createLoop} = await upstream("game/loop");
const {AIM_LIMIT} = await upstream("game/delivery");
const {SHEET} = await upstream("physics/constants");
const {CHALLENGES} = await upstream("game/challenges");
const weights = ["guard", "draw", "freeze", "takeout", "peel"];
const frameMs = 1000 / 120;

function position(s) {
  return {x: s.x, y: s.y, team: s.team, removed: s.removed || !s.inPlay};
}

// bindInput installs the same keyboard and pointer listeners as in the browser.
// The canvas uses normalized coordinates, with (0, 0) at the top left.
function input(state) {
  const surface = new EventTarget();
  surface.getBoundingClientRect = () => ({left: 0, top: 0, width: 1, height: 1});
  const keyboard = new EventTarget();
  const original = globalThis.window;
  try {
    globalThis.window = keyboard;
    bindInput(state, {surface}, {});
  } finally {
    if (original === undefined) delete globalThis.window;
    else globalThis.window = original;
  }
  return {
    key(code, down = true) {
      keyboard.dispatchEvent(Object.assign(new Event(down ? "keydown" : "keyup"), {code}));
    },
    aim(millimetres) {
      const clientX = (millimetres / (AIM_LIMIT * 1000) + 1) / 2;
      surface.dispatchEvent(Object.assign(new Event("pointerdown"), {clientX, clientY: 0.25, button: 0}));
      keyboard.dispatchEvent(new Event("pointerup"));
    },
  };
}

export class Match {
  constructor() {
    this.state = game.createGameState();
    this.loop = createLoop(this.state, {aiPlanner: {}});
    this.input = input(this.state);
  }

  load(id) {
    this.event = CHALLENGES.find(c => c.id === id);
    if (!this.event) throw Error("Missing challenge");
    // As in the game's retry handler, the next setup keeps the current ice.
    game.seedChallenge(this.state, id);
    this.hogBefore = this.state.stats.hogViolations;
    this.frames = 0;
    this.path = [];
    this.loop.step(frameMs);
    return this.sheet();
  }

  sheet() {
    const s = this.state, event = this.event;
    const preview = s.preview.filter((_, i) => i % 18 === 0 || i === s.preview.length - 1);
    return {
      id: event.id, target: {x: event.target.x, y: event.target.y},
      thresholds: event.thresholds, event: event.shotType, stones: s.stones.map(position),
      tee: SHEET.TEE_Y, hog: SHEET.HOG_LINE_Y, house: SHEET.HOUSE_RADIUS, back: SHEET.BACK_LINE_Y,
      phase: s.mode, aim: s.aimX, spin: s.spin, charge: s.powerCharge, increasing: s.powerDirection > 0,
      weight: s.selectedWeight, preset: s.weightPresets[s.selectedWeight].velocity,
      travel_frames: this.frames, path: this.path.slice(),
      preview: preview.map(p => [Number(p.x.toFixed(6)), Number(p.y.toFixed(6))]),
    };
  }

  travel(frames, sweep) {
    const s = this.state;
    if (sweep) this.input.key("Space");
    const released = game.getMovingStone(s);
    for (let i = 0; i < frames && s.mode === "travel"; i++) {
      this.loop.step(frameMs);
      this.frames++;
      if (this.frames % 36 === 0 || s.mode === "result") this.path.push([released.x, released.y]);
    }
    if (sweep) this.input.key("Space", false);
  }

  step(command) {
    const [action, value] = command.split(" ");
    const {state: s, input: controls} = this;
    const frames = Number(value);
    let applied = true;
    if (action === "weight") controls.key("Digit" + (weights.indexOf(value) + 1));
    else if (action === "spin") controls.key(value === "1" ? "KeyQ" : "KeyE");
    else if (action === "left" || action === "right") controls.key(action === "left" ? "ArrowLeft" : "ArrowRight");
    else if (action === "aim" && ["aim", "charge-ready"].includes(s.mode)) controls.aim(Number(value));
    else if (action === "arm" && s.mode === "aim") {
      controls.key("Space");
      controls.key("Space", false);
    } else if (action === "charge" && ["charge-ready", "power"].includes(s.mode)) {
      if (s.mode === "charge-ready") controls.key("Space");
      if (frames > 0) this.loop.step(frames * frameMs);
    } else if (action === "cancel" && s.mode === "power") controls.key("Escape");
    else if (action === "release" && s.mode === "power") {
      controls.key("Space", false);
      const stone = game.getMovingStone(s);
      this.path.push([stone.x, stone.y]);
    } else if (action === "wait" && s.mode !== "travel") this.loop.step(frames * frameMs);
    else if ((action === "coast" || action === "sweep") && s.mode === "travel") {
      this.travel(frames, action === "sweep");
    } else applied = false;

    const sheet = this.sheet();
    if (s.mode !== "result") return {sheet, applied};
    if (!Number.isFinite(s.challengeResult)) throw Error("Missing native result");
    const result = {
      id: sheet.id, metric: s.challengeResult, medal: s.challengeMedal, note: s.challengeSummary,
      stones: sheet.stones, touch: s.deliveredTouched, hogged: s.stats.hogViolations > this.hogBefore,
      path: sheet.path, travel_frames: this.frames,
    };
    return {sheet, applied, result};
  }
}
