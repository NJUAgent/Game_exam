// Host the native controller and turn loop without starting WebGL or Howler.
"use strict";
const path = require("node:path");
const readline = require("node:readline");

globalThis.document = {querySelector: () => ({clientWidth: 960, clientHeight: 640})};
globalThis.window = {addEventListener() {}, localStorage: {getItem: () => null, setItem() {}}};
globalThis.Image = class {};
Object.defineProperty(globalThis, "navigator", {value: {getGamepads: () => []}});
globalThis.setTimeout = () => {};  // Only delayed sound effects in the game module.
console.log = console.error;
const load = name => require(path.resolve(process.argv[2], name + ".js"));
const game = load("game");
const {ItemType, TerrainType, GuardStates} = load("game-map");
const {GameMode} = load("types");

function start(seed, level) {
    const audio = new Proxy({}, {get: () => ({play: () => ({subtitle: ""})})});
    const pool = {empty() {}};
    const touch = {clearMotion() {}, endFrame() {}};
    const state = game.initState(String(seed), audio, audio, pool, pool, touch);
    game.startResumeConfiguredGame(state);
    if (level > 1) game.setupLevel(state, level - 1);
    return state;
}

const keys = {
    up: "ArrowUp", down: "ArrowDown", left: "ArrowLeft", right: "ArrowRight",
    wait: "Period",
};

function press(state, action) {
    const leap = action.startsWith("leap_");
    const direction = leap ? action.slice(5) : action;
    if (!Object.hasOwn(keys, direction) || (leap && direction === "wait")) {
        throw new Error("Unknown input");
    }
    const codes = leap ? ["ShiftLeft", keys[direction]] : [keys[direction]];
    const events = codes.map(code => ({code, preventDefault() {}}));
    for (const event of events) state.keyboardController.keyDownHandler(event);
    game.updateControllerState(state);
    for (const event of events.reverse()) state.keyboardController.keyUpHandler(event);
}

function terrain(cell) {
    if (!cell.seen) return "?";
    if (cell.hidesPlayer) return "H";
    const name = TerrainType[cell.type];
    if (name.startsWith("Wall")) return "#";
    if (name.startsWith("OneWayWindow")) return {N: "^", S: "v", W: "<", E: ">"}[name.at(-1)];
    if (name === "GroundWater") return "~";
    if (name === "GroundGrass") return ",";
    if (name === "GroundWoodCreaky" && (cell.lit || cell.identified)) return "!";
    return ".";
}

function observe(state) {
    const {player, gameMap, levelStats} = state;
    const {cells} = gameMap;
    const xy = ([x, y]) => [x, cells.sizeY - 1 - y];
    const [x, y] = xy(player.pos);
    const map = [], light = [], items = [], guards = [];
    for (let row = cells.sizeY - 1; row >= 0; --row) {
        const line = [], lamps = [];
        for (let col = 0; col < cells.sizeX; ++col) {
            const cell = cells.at(col, row);
            line.push(terrain(cell));
            lamps.push(cell.seen && cell.lit > 0 ? "1" : "0");
        }
        map.push(line);
        light.push(lamps.join(""));
    }
    for (const item of gameMap.items) {
        const cell = cells.atVec(item.pos);
        if (!cell.seen) continue;
        const [ix, iy] = xy(item.pos);
        const name = ItemType[item.type];
        items.push([ix, iy, name]);
        if (name.startsWith("Portcullis")) map[iy][ix] = "=";
        else if (name.startsWith("Door")) map[iy][ix] = "+";
        else if (name.startsWith("LockedDoor")) map[iy][ix] = "X";
        else if (name.startsWith("Torch")) map[iy][ix] = "T";
        else if (cell.blocksPlayerMove || name === "DrawersShort" ||
                 name.includes("VaultTreasureBox") || name === "TreasurePlinth") map[iy][ix] = "O";
    }
    // renderGuards and renderIconOverlays include nearby silhouettes and speakers.
    for (const guard of gameMap.guards) {
        if (!cells.atVec(guard.pos).seen && !guard.speaking &&
            player.pos.squaredDistance(guard.pos) > 36) continue;
        guards.push([...xy(guard.pos), guard.dir[0], -guard.dir[1],
                     GuardStates[guard.overheadIcon()], guard.hasPurse,
                     guard.hasTorch, guard.hasVaultKey]);
    }
    const seen = gameMap.numCellsSeen() - gameMap.numPreRevealedCells;
    const cellsTotal = gameMap.numCells() - gameMap.numPreRevealedCells;
    return {
        level: state.level + 1, turns: state.turns, x, y,
        hp: player.health, loot: state.lootStolen, total: state.lootAvailable,
        mapped: Math.floor(100 * seen / cellsTotal), seen, cells: cellsTotal,
        spotted: levelStats.numSpottings, knockouts: levelStats.numKnockouts,
        hidden: player.hidden(gameMap), noisy: player.noisy, key: player.hasVaultKey,
        air: player.turnsRemainingUnderwater, ready: state.finishedLevel,
        escaped: state.gameMode === GameMode.MansionComplete,
        map: map.map(row => row.join("")), light, items, guards,
    };
}

if (require.main === module) {
    const state = start(process.argv[3], Number(process.argv[4]));
    const send = () => process.stdout.write(JSON.stringify(observe(state)) + "\n");
    send();
    readline.createInterface({input: process.stdin}).on("line", line => {
        press(state, JSON.parse(line));
        send();
    });
}
module.exports = {start, press, observe};
