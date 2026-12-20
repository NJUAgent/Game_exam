// Headless host for the pinned Fishing Trouble browser release.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { createInterface } from 'node:readline';
import vm from 'node:vm';

const source = readFileSync(join(process.argv[2], 'game.js'), 'utf8');
const context = vm.createContext({});
const entry = 'mi.main();ud.run()';
if (!source.includes(entry)) throw new Error('Unexpected game entry point');

// The release bundles its own CastleDB tables. Initialise them before detaching
// the browser graphics and audio loaders. These aliases are specific to this build.
const headless = `
Pb.initResources();
let seed = 42;
Math.random = () => {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
};
const noop = () => {};
const dummyTile = () => ({
    innerTex: {set_wrap: noop}, width: 32, height: 32, sub: dummyTile, setSize: noop,
});
const silent = {stop: noop, fadeTo: noop, addEffect: noop};
const asset = {
    play: () => silent, toTile: dummyTile, toBitmap: noop, toFont: noop,
    toSprite2D(parent) {
        return Object.assign(new ta(parent), {
            animation: {play: noop}, tile: dummyTile(),
        });
    },
};
S.get_loader = () => ({loadCache: () => asset, load: () => asset});
sa.fromColor = dummyTile;
ub = function(font, parent) {
    return Object.assign(new ta(parent), {
        set_textAlign: noop, set_textColor: noop, text: '', set_text(t) {this.text=t}, set_maxWidth: noop,
        get_textHeight: () => 12, get_textWidth: () => 12,
    });
};
Me = function(tile, a, b, c, d, parent) {
    return Object.assign(new ta(parent), {set_width: noop, set_height: noop});
};
$g = ta; // rope drawing
ih = function() {return {bind: noop, unbind: noop}}; // shop blur
Pd.to = noop; // transition to the ending screen
ad.prototype.onAdd = ta.prototype.onAdd;
ad.prototype.onRemove = ta.prototype.onRemove;
const scene = Object.assign(new ta(), {width: 640, height: 360});
scene.onAdd();
ta.prototype.getScene = () => scene;
const game = Pb.instance = {
    s2d: scene, entities: new Kd(), sound: Object.create(oi.prototype),
};
const state = new Mf(Sd.Normal);
state.game = game;
state.onEnter();
globalThis.host = {state, game, phases: Ya, events: Pa, directions: V, data: yb};
`;
vm.runInContext(source.replace(entry, () => headless), context);
const {state: s, game, phases, events, directions, data} = context.host;

const kinds = ['line', 'pole', 'hook', 'sinker', 'magnet', 'shield'];
const codes = {up: 38, right: 39, down: 40, left: 37, use: 32};
const phaseName = ['cast', 'dive', null, null, 'arrows', 'shop'];
const catches = Object.fromEntries(data.fish.all.map(fish => [fish.ID, 0]));
const round = x => Math.round(1000*x)/1000;
let ticks = 0, best = 0, deepest = 0, instant = 0;

const sales = [];
const landed = () => s.killedFish.map(f => f.data.ID);

function tick() {
    const day = s.currentRound;
    const before = s.gold;
    const sinking = s.currentPhase === phases.Sinking;
    s.update(1/60);
    game.entities.update(1/60);
    if (sinking) {
        instant += s.gold - before;
        deepest = Math.max(deepest, Math.round(s.hook.y));
    }
    if (day !== s.currentRound) sales.push([s.unlocked.get(2), landed()]);
    ++ticks;
}

function advance(action) {
    const keys = action === 'wait' ? [] : action.split('_', s.currentPhase === phases.Sinking ? 2 : 1).map(k => codes[k]);
    const prev = s.caught;
    for (const keyCode of keys) s.onEvent({kind: events.EKeyDown, keyCode});
    if (s.caught > prev) {
        ++catches[s.killedFish.at(-1).data.ID];
        best = Math.max(best, s.currentCombo);
    }
    const count = s.currentPhase === phases.Sinking ? 24 :
                  s.currentPhase === phases.Throwing ? 12 : 6;
    for (let i=0; i<count; ++i) tick();
    for (const keyCode of keys) s.onEvent({kind: events.EKeyUp, keyCode});

    // No controls are needed between the end of a dive and the first
    // arrow, or between the last arrow and the opening of the shop.
    while (s.currentPhase === phases.PreparingReel || s.currentPhase === phases.ReelingIn ||
           (s.currentPhase === phases.Catching && s.arrows.isFinished())) tick();
}

function observe() {
    const b = s.boosterThing, h = s.hook, shop = s.shop;
    const phase = phaseName[s.currentPhase._hx_index];
    const nearby = item => item.y >= h.y-340 && item.y <= h.y+540;
    const upgrades = Object.fromEntries(kinds.map((k, i) => [k, s.unlocked.get(i)]));
    const offers = shop.itemList.items.map(({info}) => [kinds[info.Type], info.UpgradeIndex, info.Price]);
    return {
        phase, days: s.currentRound-1, ticks, gold: s.gold, earned: s.totalGold, instant,
        caught: s.caught, missed: s.missed, best, deepest, landed: catches, paid: s.wonGame,
        ...upgrades, sales, pending: phase === 'arrows' ? landed() : [],
        boost: b.boosts, ready: b.inArea, angle: round(b.arrow.rotation), spin: round(b.v),
        boost_time: round(s.boostTime), time: round(phase === 'arrows' ? s.punchTime :
            phase === 'dive' ? s.catchTime : 0),
        x: round(h.x), y: round(h.y), vx: round(h.vx), vy: round(h.vy),
        ax: round(h.ax), ay: round(h.ay), depth: round(s.currentDepth),
        speed: s.sinkSpeed, length: s.reelLength, weight: round(s.caughtWeight),
        capacity: s.maxWeight, multiplier: s.goldMultiplier, radius: s.catchRadius,
        load: s.caughtFish.filter(f => !f.dead).map(f => f.data.ID),
        fish: s.allFish.filter(nearby).map(f => [f.data.ID, f.x, f.y]),
        mines: s.mines.filter(nearby).map(m => [m.x, m.y]),
        combo: s.currentCombo,
        arrows: s.arrows.arrowCollections.map(c => [c.fish.data.ID, c.arrows.map(a =>
            directions.__constructs__[a.dir._hx_index].toLowerCase())]),
        shop: phase !== 'shop' ? null : {
            offers, selected: shop.itemListSelected ? offers[shop.itemList.selectedIndex][0] :
                shop.buttons.selectedIndex === 0 ? 'debt' : 'fish',
        },
    };
}

console.log(JSON.stringify(observe()));
for await (const line of createInterface({input: process.stdin})) {
    advance(JSON.parse(line));
    console.log(JSON.stringify(observe()));
}
