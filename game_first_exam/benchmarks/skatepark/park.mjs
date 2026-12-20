// Advance the original Pro controls, collision world, physics and score at 120 Hz.
import { createInterface } from 'node:readline';
import { pathToFileURL } from 'node:url';

globalThis.location = { search: '?mode=pro' };
globalThis.addEventListener = () => {};
globalThis.document = { addEventListener };
const load = name => import(pathToFileURL(process.argv[2] + '/' + name + '.mjs'));
const { rng } = await load('core/util');
const { settings } = await load('core/settings');
const { Input } = await load('core/input');
const { buildPark } = await load('world/park');
const { CollisionWorld } = await load('world/collision');
const { SkatePhysics } = await load('player/physics');
const { TrickTracker } = await load('player/tricks');

Math.random = rng(42);
const park = buildPark();
const mesh = park.builder;
const world = new CollisionWorld(mesh.collisionGeometry(), mesh.cSurf, park.grindLines);
const body = new SkatePhysics(world);
const input = new Input(document);
input.attach(body);
if (settings.controlMode !== 'pro' || input.autoActive || Object.values(body.assist).some(Boolean)) {
    throw new Error('Expected unassisted Pro mode');
}
body.reset(park.spawn.pos, park.spawn.heading);
Math.random = rng(42);

const tracker = new TrickTracker();
const dt = 1 / 120;
const round = n => +n.toFixed(3);
const xyz = v => v.toArray().map(round);
let ticks = 0, held = 'coast', feature = null, events = [];
let line = [], last = [], banked = 0, total = 0;
const banks = [];

function tick() {
    ticks++;
    input.poll(dt);
    body.events.length = 0;
    body.step(dt, input.sample(body.mode === 'air'));
    for (const event of body.events) {
        const { type } = event;
        events.push(type);
        if (type === 'grindStart') feature = body.grind.line.name;
        tracker.onTrick = (name, points, bail) => {
            if (bail) line = [];
            if (points) line.push([name, points, type === 'grindEnd' ? feature : null,
                                  Math.round((event.time ?? 0) * 120)]);
        };
        tracker.event(event);
        if (type === 'grindEnd') feature = null;
    }
    const value = tracker.combo * tracker.mult;
    tracker.update(dt, body.mode === 'ride', body.manual.active || body.kickturn.t >= 0);
    if (!tracker.inLine && value) {
        last = line;
        line = [];
        banked = value;
        total += value;
        banks.push({ticks, value, awards: last});
        events.push('bank');
    }
}

function play(action) {
    held = action;
    events = [];
    const key = word => action.includes(word);
    input.scripted = {
        KeyW: key('push'), KeyS: key('brake'), KeyA: key('left'), KeyD: key('right'),
        Space: key('crouch'), KeyF: key('flip'), KeyE: key('grind'), ShiftLeft: key('manual')
    };
    for (let i = 0; i < 18 && body.mode !== 'bail'; i++) tick();
}

function state() {
    const grind = body.grind;
    return {
        ticks, held, events, mode: body.mode, controls: settings.controlMode,
        position: xyz(body.pos), velocity: xyz(body.vel), nose: xyz(body.fwd), speed: round(body.speed),
        crouch: round(body.crouchTime), fakie: body.fakie, wobble: round(body.wobble),
        air: body.mode === 'air' ? round(body.airTime) : 0,
        flip: body.flip?.name ?? null, flip_progress: body.flip ? round(body.flipProgress()) : 0,
        spin: body.mode === 'air' ? round(body.airYaw) : 0,
        grind: grind?.line.name ?? null, style: grind?.style ?? null, manual: body.manual.active,
        balance: round(grind?.balance ?? (body.manual.active ? body.manual.balance : 0)),
        hold: round(grind?.time ?? (body.manual.active ? body.manual.time : 0)),
        line, pending: tracker.combo * tracker.mult, idle: tracker.inLine ? round(tracker.idle) : 0,
        last, banked, best: tracker.best, total, banks
    };
}

function report() {
    console.log(JSON.stringify(state()));
}
report();
for await (const raw of createInterface({ input: process.stdin })) {
    play(JSON.parse(raw));
    report();
}
