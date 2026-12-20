// Continuous native waves with in-memory save data and keyboard events.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { createInterface } from 'node:readline';
import { runInThisContext } from 'node:vm';

// Let the original paintValley run. Its layout draws consume the game's RNG.
const noop = () => {};
const ctx = new Proxy({}, { get: () => () => ({ addColorStop: noop }) });
const canvas = () => ({ getContext: () => ctx });
const keys = {};
const saves = new Map();
globalThis.document = { getElementById: canvas, createElement: canvas };
globalThis.localStorage = { getItem: k => saves.get(k) ?? null, setItem: (k, v) => saves.set(k, v) };
globalThis.addEventListener = (type, handler) => { keys[type] = handler; };
globalThis.requestAnimationFrame = noop;
globalThis.setTimeout = noop;
globalThis.self = globalThis.window = globalThis;

// Only the optional sound effect lottery uses Math.random in the native update.
let seedAudio = Number(process.argv[3]);
Math.random = () => (seedAudio = (Math.imul(48271, seedAudio) >>> 0)) / 2 ** 32;
runInThisContext(readFileSync(join(process.argv[2], 'g.js'), 'utf8'), { filename: 'g.js' });
const ph = globalThis.PH;
const readSun = runInThisContext('() => sun.y');
const readShop = runInThisContext(`() => ({
    upgrades: Object.fromEntries(UPS.map(u => [u.n, up(u.k)])),
    prices: UPS.map(u => up(u.k) < u.max ? u.cost(up(u.k)) : null),
    next_band: BANDS[UNLOCK_ORDER[S.bands.length - 3]]?.n ?? null,
    band_price: UNLOCK_COST[S.bands.length - 3] ?? null
})`);
const dirs = { wait: '', up: 'w', down: 's', left: 'a', right: 'd',
               upleft: 'wa', upright: 'wd', downleft: 'sa', downright: 'sd' };
let ticks = 0, flareTicks = 0, held = null;
ph.press('enter');

function play(action) {
    held = action;
    if (ph.state().screen === 'prism') {
        if (action === 'enter' || /^[1-6]$/.test(action)) ph.press(action);
        return;
    }
    const parts = action.split('+');
    const dir = parts[0].replace(/^tap/, '');
    const moving = dirs[dir] ?? '';
    const modifiers = (parts.includes('flare') ? ' ' : '') +
        (parts.includes('wide') ? 'e' : parts.includes('narrow') ? 'q' : '');
    const duration = parts[0].startsWith('tap') ? 3 : 15;
    for (const key of moving + modifiers) keys.keydown({ key, preventDefault: noop });
    for (let i = 0; i < 15; i++) {
        if (i === duration) for (const key of moving) keys.keyup({ key });
        const before = ph.state();
        if (before.screen !== 'play') break;
        ph.step(1 / 60);
        if (ph.state().vig < before.vig) flareTicks++;
        ticks++;
    }
    for (const key of moving + modifiers) keys.keyup({ key });
}

const round = (v, digits = 3) => +v.toFixed(digits);
function report() {
    const { screen, wave, light, vig, waveT, bands, popped, killed, spread } = ph.state();
    const state = {
        ticks, held, screen, wave, light, popped, killed,
        vigour: round(vig, 6), flare_ticks: flareTicks, remaining: round(Math.max(0, waveT)),
        upgrades: readShop().upgrades, bands: bands.map(i => ph.BANDS[i].n)
    };
    if (screen === 'prism') {
        state.shop = readShop();
        delete state.shop.upgrades;
    } else {
        state.horn = [round(ph.horn().x), round(ph.horn().y)];
        state.sun = [-10, round(readSun())];
        state.spread = round(spread);
        state.angles = bands.map(i => round(ph.bandAngle(i), 5));
        state.reach = ph.reach();
        state.blooms = [];
        state.blights = [];
        state.geodes = [];
        state.cairns = [];
        for (const e of ph.ents()) {
            if (e.x - e.r > 960) continue;
            // The HUD health bar saturates at the original maximum.
            const hp = Math.min(e.mx, Math.max(0, e.hp));
            const item = { x: round(e.x), y: round(e.y), hp: round(hp) };
            if (e.t === 'geode') state.geodes.push({ ...item, seen: round(e.seen), forge: round(e.forge) });
            if (e.t === 'cairn') state.cairns.push({ ...item, wake: round(e.wake) });
            if (e.t === 'bloom') state.blooms.push({ ...item, growth: round(e.grow, 4) });
            if (e.t === 'blight') state.blights.push({ ...item, radius: round(e.r), chilled: e.chill > 0 });
        }
    }
    console.log(JSON.stringify(state));
}
report();
for await (const raw of createInterface({ input: process.stdin })) {
    play(JSON.parse(raw));
    report();
}
