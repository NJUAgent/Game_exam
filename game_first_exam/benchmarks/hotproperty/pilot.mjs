// Drive the external update loop with a native keyboard control record per tick.
import { createInterface } from 'node:readline';
import { pathToFileURL } from 'node:url';
import { join } from 'node:path';

const load = name => import(pathToFileURL(join(process.argv[2], name + '.mjs')));
const { resetGame, createGame } = await load('state');
const { BUILDINGS, WINDOWS, TOTAL_VALUE } = await load('layout');
const { TEXT } = await load('texts');
const { WATER_PER_TICK } = await load('constants');
const { update, bucketPos, bucketSize, supplyCrate } = await load('logic');

// A single seeded source for the game's Math.random calls, including effects.
let seed = Number(process.argv[3]);
Math.random = () => {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
};

const g = createGame();
resetGame(g);
let held = null, filled = 0, poured = 0, upgrade = 0, supplyGain = 0;
let outs = 0, burnt = 0;
const events = {
    sound(name) {
        if (name === 'hiss') outs++;
        if (name === 'lost') burnt++;
    },
    vibrate() {},
    end() {}
};
const round = n => +n.toFixed(3);
const buildings = BUILDINGS.map(b => [b.x, b.w, b.base, b.floorH, b.floors, b.cols]);

function advance(action) {
    held = action;
    const keys = action.split('+');
    const duration = key => keys.includes(key) ? 30 :
        keys.includes('half' + key) ? 15 : keys.includes('tap' + key) ? 5 : 0;
    const left = duration('left'), right = duration('right');
    const up = duration('up'), down = duration('down');
    for (let i = 0; i < 30 && !g.ending; i++) {
        const { water, bucket } = g.heli;
        update(g, TEXT.en, {
            left: i < left, right: i < right, up: i < up, down: i < down,
            target: null, drop: keys.includes('drop')
        }, events);
        const h = g.heli;
        if (bucket !== h.bucket) {
            // A swap replaces the remaining water after any pour on this tick.
            upgrade = g.frame;
            const used = h.dropping ? Math.min(water, WATER_PER_TICK) : 0;
            poured += used;
            supplyGain += h.water - water + used;
        } else if (h.refilling) {
            filled += h.water - water;
        } else {
            poured += water - h.water;
        }
    }
}

function report() {
    const h = g.heli, b = bucketPos(h), size = bucketSize(h);
    const fires = [], wet = [], ruins = [];
    g.fire.forEach((f, id) => {
        const w = WINDOWS[id];
        if (f.state === 'burning') fires.push({
            id, price: w.price, x: round(w.cx), y: round(w.cy), w: round(w.w), h: round(w.h), heat: round(f.heat)
        });
        if (f.state === 'burnt') ruins.push(id);
        else if (f.wet > 0) wet.push(id);
    });
    const supply = g.supply;
    console.log(JSON.stringify({
        ticks: g.frame, held, level: g.level, end: g.ending?.reason ?? null, wind: round(g.wind),
        heli: [h.x, h.y].map(round), velocity: [h.vx, h.vy].map(round),
        hp: round(h.hp), smoke: h.inSmoke,
        bucket: [b.x, b.y].map(round), size: [size.w, size.h], swing: round(h.swing),
        water: round(h.water), capacity: size.capacity, refilling: h.refilling, dropping: h.dropping,
        river_litres: round(filled), poured: round(poured), supply_gain: round(supplyGain),
        upgraded_at: upgrade, extinguished: outs, burnt, saved: g.saved, lost: g.lost, total: TOTAL_VALUE,
        buildings, fires, wet, ruins,
        drops: g.drops.filter((_, i) => i % 5 === 0).map(d => [Math.round(d.x), Math.round(d.y)]),
        crew: g.crew ? { phase: g.crew.phase, x: round(g.crew.x) } : null,
        supply: supply ? {
            phase: supply.phase, x: round(supply.x),
            crate: supply.phase === 'waiting' ? supplyCrate(supply.x) : null
        } : null
    }));
}

report();
for await (const raw of createInterface({ input: process.stdin })) {
    advance(JSON.parse(raw));
    report();
}
