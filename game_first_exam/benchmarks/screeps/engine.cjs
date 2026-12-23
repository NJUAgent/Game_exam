// Drives the upstream local server one tick at a time. Bot code runs in the native runtime.
const fs = require("node:fs");
const path = require("node:path");
const readline = require("node:readline");
const { createHash } = require("node:crypto");
const { ScreepsServer, TerrainMatrix } = require("/engine/dist/src/main.js");

const room = "W0N1";
const [botPath, stateDir, portText, rawLayout] = process.argv.slice(2);
const layout = JSON.parse(rawLayout);
const controllerPos = layout.controller;
const sources = layout.sources;
const roadCost = 300;
let construction = 0;
let checkpoint = null;
const delivered = [0, 0], upgraded = [0, 0];
let previous = [0, 0];
const bot = fs.readFileSync(botPath, "utf8");
const sourceHash = createHash("sha256").update(bot).digest("hex");
const server = new ScreepsServer({ path: stateDir, logdir: path.join(stateDir, "logs"), port: Number(portText) });
let ticks = 0;
let reached = null;

// The sim's private evidence stream is never sent to the agent. Rendering
// happens later. An incomplete stream cannot serve as formal exam evidence.
const roomLog = process.env.SCREEPS_ROOM_LOG
    ? fs.createWriteStream(process.env.SCREEPS_ROOM_LOG) : null;
roomLog?.on("error", () => roomLog.destroy());

function emit(value, objects) {
    process.stdout.write("GAME_EXAM " + JSON.stringify(value) + "\n");
    if (roomLog?.writable) {
        try {
            roomLog.write(JSON.stringify({state: value, objects}) + "\n");
        } catch {
            roomLog.destroy();
        }
    }
}

async function snapshot(line = "") {
    const objects = await server.world.roomObjects(room);
    const controller = objects.find(o => o.type === "controller");
    const spawn = objects.find(o => o.type === "spawn");
    if (!controller) throw new Error("native room lacks its controller");
    if (controller.level >= 2 && reached === null) reached = ticks;
    const creeps = objects.filter(o => o.type === "creep" && o.user === controller.user)
        .map(o => [o.name, o.x, o.y, o.store?.energy ?? 0]).sort((a, b) => a[0].localeCompare(b[0]));
    // Only one actor order is executed per worker. Its store delta excludes
    // passive spawn regeneration, failed transfers and the cost of spawning.
    const actions = line.split(" ").slice(1);
    for (const [i, name] of ["A", "B"].entries()) {
        const worker = creeps.find(row => row[0] === name);
        const energy = worker ? worker[3] : 0;
        const spent = worker ? Math.max(0, previous[i] - energy) : 0;
        if (actions[i] === "deposit") delivered[i] += spent;
        if (actions[i] === "build") construction += spent;
        if (actions[i] === "upgrade") {
            const remaining = 200 - upgraded[0] - upgraded[1];
            upgraded[i] += Math.min(spent, remaining);
        }
        previous[i] = energy;
    }
    if (upgraded[0] + upgraded[1] !== (reached === null ? controller.progress || 0 : 200))
        throw new Error("native level progress and worker contributions disagree");
    if (layout.site) {
        const site = objects.find(o => o.type === "constructionSite");
        const road = objects.some(o => o.type === "road" && o.x === layout.site[0] && o.y === layout.site[1]);
        const actual = road ? layout.work : site?.progress - (roadCost - layout.work);
        if (construction !== actual)
            throw new Error("native road and worker construction costs disagree");
    }
    if (layout.site && ticks === layout.checkTick) {
        checkpoint = {ticks, delivered: delivered.slice(), upgraded: upgraded.slice(), built: construction};
    }
    emit({
        ...(layout.order && ticks >= layout.order.issued_at ? {order: layout.order} : {}),
        ...(checkpoint ? {checkpoint} : {}),
        sources, controller: controllerPos, walls: layout.walls, swamps: layout.swamps,
        source_energy: sources.map(([x, y]) =>
            objects.find(o => o.type === "source" && o.x === x && o.y === y).energy),
        ...(layout.site ? {site: layout.site, built: construction, required: layout.work} : {}),
        delivered, upgraded,
        room, ticks, game_time: Number(await server.world.gameTime), source_sha256: sourceHash,
        controller_level: controller.level,
        controller_progress: controller.progress || 0,
        ticks_to_level_2: reached,
        spawn_energy: spawn?.store?.energy ?? null,
        creeps,
    }, objects);
}

async function run() {
    await server.world.reset();
    await server.world.addRoom(room);
    const terrain = new TerrainMatrix();
    if (layout) {
        for (const type of ["wall", "swamp"])
            for (const [x1, y1, x2, y2] of layout[type + "s"])
                for (let x = x1; x <= x2; x++)
                    for (let y = y1; y <= y2; y++) terrain.set(x, y, type);
    }
    await server.world.setTerrain(room, terrain);
    await server.world.addRoomObject(room, "controller", ...controllerPos, { level: 0 });
    for (const [index, pos] of sources.entries()) {
        await server.world.addRoomObject(room, "source", ...pos, {
            energy: layout.energy[index], energyCapacity: 3000, ticksToRegeneration: 300,
        });
    }
    const player = await server.world.addBot({ username: "player", room, x: 25, y: 25, modules: { main: bot } });
    if (layout.site) {
        await server.world.addRoomObject(room, "constructionSite", ...layout.site, {
            user: player.id, structureType: "road", progressTotal: roadCost, progress: roadCost - layout.work,
        });
    }
    await server.start();
    await snapshot();
    const input = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
    for await (const line of input) {
        if (line === "close") break;
        // Adapter.step has already validated the whole three-token enum.
        const env = server.common.storage.env;
        await env.set(env.keys.MEMORY + player.id, JSON.stringify({command: line}));
        await server.tick();
        ticks += 1;
        await snapshot(line);
    }
}

run().then(() => {
    server.stop();
    if (roomLog?.writable) roomLog.end(() => process.exit(0));
    else process.exit(0);
}).catch(error => {
    console.error(error);
    server.stop();
    process.exit(1);
});
