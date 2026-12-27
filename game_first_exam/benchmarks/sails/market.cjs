/** Run the release's worker with a deterministic requestAnimationFrame clock. */
const {readFileSync} = require("node:fs");
const {createRequire} = require("node:module");
const {resolve} = require("node:path");
const vm = require("node:vm");
const readline = require("node:readline");

const WIDTH = 720;
const HEIGHT = 480;
const FPS = 60;
const round = x => Math.round(1000 * x) / 1000;

async function launch(page, seed) {
    const source = readFileSync(page, "utf8").split("<script>").pop().split("</script>")[0];
    const {createCanvas} = createRequire(resolve(page))("@napi-rs/canvas");
    const labels = new WeakMap();
    function OffscreenCanvas(width, height) {
        const canvas = createCanvas(width, height);
        const context = canvas.getContext("2d");
        const text = [];
        labels.set(canvas, text);
        const write = context.fillText.bind(context);
        const clear = context.clearRect.bind(context);
        context.fillText = (value, ...position) => {
            text.push([String(value), context.fillStyle]);
            write(value, ...position);
        };
        context.clearRect = (...bounds) => {
            text.length = 0;
            clear(...bounds);
        };
        return canvas;
    }

    const math = Object.create(Math);
    math.random = () => ((seed = (1664525 * seed + 1013904223) >>> 0) / 4294967296);
    let now = 0;
    let frame;
    const timers = [];
    const self = {WorkerGlobalScope:true};
    const context = vm.createContext({
        self, Math:math, OffscreenCanvas,
        performance:{now:() => now},
        setTimeout(callback, milliseconds) {
            timers.push({at:now + milliseconds, callback});
            timers.sort((a,b) => a.at - b.at);
        },
        requestAnimationFrame(callback) { frame = callback; },
    });
    // Keep references to the existing scene graph for read-only observation.
    const start = "l.U=Aa(e)";
    if (!source.includes(start)) throw Error("Unexpected Sails release");
    vm.runInContext(source.replace(start, "globalThis.scene={game:l,islands:k,ports:d,ship:f}," + start), context);
    const canvas = new OffscreenCanvas(WIDTH, HEIGHT);
    await self.onmessage({data:{canvas}});
    async function advanceTimers() {
        while (timers.length && timers[0].at <= now) {
            timers.shift().callback();
            await new Promise(resolve => setImmediate(resolve));
        }
    }
    // The non-interactive opening story schedules the main loop on completion.
    while (!frame) {
        now = timers[0].at;
        await advanceTimers();
    }
    const {game, islands, ports, ship} = context.scene;
    let frames = 0;
    const epoch = now;
    const visited = new Set();
    const screens = new Set();
    let bought = 0, sold = 0;
    let receipt = null;
    let debt = null;
    const packet = keys => self.onmessage({data:{input:{keys}}});
    const menu = () => game.j.B?.[8];
    function view() {
        const [x, y] = game.g.position;
        const [cx, cy] = game.g.anchor[0];
        const visible = ([u,v]) => Math.abs(u-cx) < WIDTH/2 && Math.abs(v-cy) < HEIGHT/2;
        const relative = ([u,v]) => [round(u-x), round(v-y)];
        const sheet = menu();
        const lines = labels.get(sheet) || [];
        const text = lines.map(pair => pair[0]);
        const highlights = lines.filter(pair => pair[1].toUpperCase() === "#FFF").map(pair => pair[0]);
        const island = islands[6][0];
        const arrow = game.g.anchor[6][0];
        const heading = ship[6][0][2];
        return {
            frames, remaining:round(game.g.v), cash:game.g.i, cargo:{...game.g.h},
            heading:round(heading),
            island:visible(island.J.L) ? relative(island.J.L) : null,
            bearing:arrow[5] > 0 ? round(arrow[2]) : null,
            ports:ports[6].filter(p => visible(p[0])).map(p => relative(p[0])),
            paused:game.g.G, text, highlights, visits:visited.size, islands:screens.size,
            bought, sold, debt,
        };
    }
    async function step(action) {
        const [keys, hold] = action.split(":");
        const pressed = {};
        const buttons = new Set(keys === "idle" ? [] : keys);
        receipt = null;
        const market = menu()?.height === 400 ? game.o.u : null;
        const before = market && keys.includes("e") ? {
            cash:game.g.i, cargo:{...game.g.h},
            stock:Object.fromEntries(Object.entries(market).map(([good, row]) => [good, row.q])),
        } : null;
        for (const key of buttons) {
            pressed[key] = true;
            await packet({...pressed});
        }
        for (let i = 0; i < Number(hold) && !game.S && debt === null; i++) {
            now = epoch + (++frames * 1000 / FPS);
            await advanceTimers();
            frame(now);
            // Let dialogue continuations schedule their timers before the next frame.
            await new Promise(resolve => setImmediate(resolve));
            if (menu()?.height === 400 && game.o.u) {
                visited.add(game.o.u);
                screens.add(islands[6][0]);
            }
            // Stop at the release's debt decision, before the follow-up
            // dialogue deducts the loan or hands over the player's ship.
            if (game.g.v < 1 && labels.get(menu())?.some(([t]) => t.includes("Your time is up!"))) {
                debt = game.g.i >= 10000;
            }
        }
        for (const key of buttons) {
            pressed[key] = false;
            await packet({...pressed});
        }
        if (before) {
            for (const [good, row] of Object.entries(market)) {
                const units = before.stock[good] - row.q;
                if (!units) continue;
                if (units > 0) ++bought;
                else ++sold;
                receipt = {
                    good, units, price:row.p, stock:[before.stock[good], row.q],
                    cash:[before.cash,game.g.i], cargo:[before.cargo[good] || 0,game.g.h[good]],
                };
            }
        }
        return view();
    }
    return {step, view, receipt:() => receipt, image:() => canvas.toBuffer("image/jpeg", 85).toString("base64")};
}
module.exports = launch;

async function main() {
    const game = await launch(process.argv[2], Number(process.argv[3]));
    const send = state => console.log(JSON.stringify({state, receipt:game.receipt(), frame:game.image()}));
    send(game.view());
    for await (const action of readline.createInterface({input:process.stdin})) {
        send(await game.step(action));
    }
}
if (require.main === module) main();
