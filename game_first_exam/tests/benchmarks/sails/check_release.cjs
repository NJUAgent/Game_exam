/** Differential check against a second worker running the untouched page script. */
const assert = require("node:assert/strict");
const {createHash} = require("node:crypto");
const {readFileSync} = require("node:fs");
const {createRequire} = require("node:module");
const {resolve} = require("node:path");
const vm = require("node:vm");
const launch = require("../../../benchmarks/sails/market.cjs");

async function originalWorker(page, seed) {
    const source = readFileSync(page, "utf8").match(/<script>([\s\S]+)<\/script>/)[1];
    const {createCanvas} = createRequire(page)("@napi-rs/canvas");
    const port = {WorkerGlobalScope:true};
    const canvas = createCanvas(720, 480);
    const pending = [];
    const random = Object.create(Math);
    random.random = () => {
        seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
        return seed / 2**32;
    };
    let tick = 0, animation;
    vm.runInNewContext(source, {
        self:port, Math:random, performance:{now:() => tick},
        OffscreenCanvas:function(w, h) {return createCanvas(w, h);},
        requestAnimationFrame:fn => {animation = fn;},
        setTimeout(fn, delay) {pending.push([tick + delay, fn]);},
    });
    await port.onmessage({data:{canvas}});
    async function timers() {
        pending.sort(([a], [b]) => a - b);
        while (pending[0]?.[0] <= tick) {
            pending.shift()[1]();
            await new Promise(resolve => setImmediate(resolve));
        }
    }
    while (!animation) {
        tick = pending[0][0];
        await timers();
    }
    const origin = tick;
    let frames = 0;
    const keys = {};
    async function change(mask, pressed) {
        if (mask === "idle") return;
        for (const key of mask) {
            if (keys[key] === pressed) continue;
            keys[key] = pressed;
            await port.onmessage({data:{input:{keys:{...keys}, V:null}}});
        }
    }
    return {
        async play(action) {
            const [mask, duration] = action.split(":");
            await change(mask, true);
            for (let i = 0; i < Number(duration); ++i) {
                tick = origin + (++frames * 1000) / 60;
                await timers();
                animation(tick);
                await new Promise(resolve => setImmediate(resolve));
            }
            await change(mask, false);
        },
        image:() => canvas.toBuffer("image/jpeg", 85),
    };
}

async function compare(page, seed, route) {
    const original = await originalWorker(page, seed);
    const tested = await launch(page, seed);
    function compareImage(step) {
        const image = original.image();
        assert(image.equals(Buffer.from(tested.image(), "base64")),
               "Seed " + seed + " frame differs at decision " + step);
    }
    compareImage(0);
    let state = tested.view();
    assert.equal(state.cash, 2000);
    assert.equal(state.remaining, 900);
    assert.deepEqual(state.cargo, {});
    let frames = 0;
    for (const [index, action] of route.entries()) {
        await original.play(action);
        state = await tested.step(action);
        frames += Number(action.split(":")[1]);
        assert.equal(state.frames, frames);
        compareImage(index + 1);
    }
    console.log(seed, "matched", 1 + route.length, "images after", frames, "frames",
                "cash", state.cash, "visits", state.visits, "trades", state.bought + state.sold);
    return state;
}

async function main() {
    const page = resolve(process.argv[2]);
    assert.equal(createHash("sha256").update(readFileSync(page)).digest("hex"),
                 "4d42f134e7478a1e841bbcb792f3fc2d91f647741775e0983ec036c57e34813d");
    const cases = new Map([[42, "dock"], [45, "cape"], [46, "coast"], [47, "harbors"], [48, "circuit"]]);
    for (let seed = 42; seed <= 53; ++seed) {
        const family = cases.get(seed);
        const route = family
            ? require("../../../tasks/sails/sails-" + family + "-i01-standard/solution/route.json")
            : ["idle:120", "q:15", "q:15", "q:15", "wd:24", "idle:12"];
        const state = await compare(page, seed, route);
        if (seed === 42) assert(state.text.includes("Weapons (15)"));
        if (seed === 45) assert.deepEqual([state.cash, state.bought, state.sold], [1874, 2, 1]);
        if (seed === 46) assert.equal(state.visits, 2);
        if (seed === 47) assert.deepEqual(state.cargo, {Khat:1, Tools:2});
        if (seed === 48) assert.deepEqual([state.islands, state.cash], [2, 2380]);
    }
}
main();
