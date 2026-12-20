// One headless game, with a disk-backed asset loader and virtual mouse input.
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { createInterface } from 'node:readline';

const [root, index, seed] = process.argv.slice(2);
const moduleAt = path => import(pathToFileURL(root + '/' + path));
const source = name => moduleAt('src/lib/' + name + '.mjs');
const THREE = await moduleAt('node_modules/three/build/three.module.js');
THREE.MathUtils.seededRandom(Number(seed));
Math.random = () => THREE.MathUtils.seededRandom();
let frames = 0;
Object.defineProperty(performance, 'now', { value: () => frames * 1000 / 60 });

const { GameEngine } = await source('engine/GameEngine');
const { AssetLoader } = await source('engine/kitbash/AssetLoader');
const { SlingshotInput, computeAimJitterAngle } = await source('engine/player/SlingshotInput');
const { GLTFLoader } = await moduleAt('node_modules/three/examples/jsm/loaders/GLTFLoader.js');
const { carnivalParkCourse } = await source('courses/carnivalParkCourse');
const { createDefaultTestHole } = await source('engine/course/CourseFraming');
const course = Number(index) ? carnivalParkCourse.holes[index - 1] : createDefaultTestHole();
const used = new Set([...course.tiles.map(t => t.kitPieceId), ...course.props.map(p => p.propId)]);
const read = path => readFileSync(root + '/static' + path);
const loader = new GLTFLoader();
const engine = new GameEngine(undefined, { headless: true });
engine.assetLoader = new AssetLoader({
    fetchFn: async path => ({ json: async () => {
        const manifest = JSON.parse(read(path));
        manifest.pieces = Object.fromEntries([...used].map(id => [id, manifest.pieces[id]]));
        return manifest;
    }}),
    textureLoader: { loadAsync: async () => new THREE.Texture() },
    gltfLoader: { loadAsync: async path => loader.parseAsync(Uint8Array.from(read(path)).buffer, '') }
});
await engine.init();
const { ballController: ball, courseManager: field } = engine;
field.loadHole(course);
if (!field.goalPosition || field.getAllTiles().length !== course.tiles.length ||
    field.getAllProps().length !== course.props.length) throw Error('Incomplete course');
engine.resetBallToTee();

// A square overhead viewport maps a 2.4 m drag to 240 pointer pixels.
// Native pointer handlers apply the release threshold, curve, jitter and impulse.
const canvas = Object.assign(new EventTarget(), {
    style: {},
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 800, height: 800 })
});
const camera = new THREE.OrthographicCamera(-4, 4, 4, -4, 0.1, 100);
camera.up.set(0, 0, -1);
const input = new SlingshotInput(canvas, camera, engine.renderPipeline.scene, ball, undefined,
                                 { eventTarget: canvas });
input.onStrokeTaken = engine.slingshotInput.onStrokeTaken;

const round = n => Math.round(n * 1000) / 1000;
const xyz = p => [p.x, p.y, p.z].map(round);
const tiles = field.getAllTiles();
const map = {
    name: course.name || 'Practice green', par: course.par,
    tee: xyz(field.spawnPosition), cup: xyz(field.goalPosition),
    tiles: tiles.map(({tileData, group, pieceTemplate}) => {
        const center = group.position;
        const point = id => {
            const socket = pieceTemplate.sockets.find(s => s.id === id);
            return socket ? xyz(new THREE.Vector3(...socket.position).applyMatrix4(group.matrixWorld)) : xyz(center);
        };
        return [tileData.isGap ? 'gap' : tileData.kitPieceId.replace(/^carnival_/, ''),
                point('LOC_Socket_In'), point('LOC_Socket_Out')];
    }),
    obstacles: field.getAllProps().filter(p => /bumper|booster|pond|lagoon/.test(p.propData.propId))
        .map(({propData, group}) => [propData.propId.replace(/^prop_(carnival_)?/, ''), xyz(group.position)])
};

let sink = null, lastShot = null;
const hazards = [];
engine.on('cupSink', event => { sink = event; });
engine.on('outOfBounds', event => { hazards.push([ball.strokes, frames, event.reason]); });
engine.on('strokeTaken', event => { lastShot = { impulse: event.impulse.map(round), frame: frames }; });

function shoot(angle, power) {
    const p = ball.getPosition();
    camera.position.set(p.x, p.y + 10, p.z);
    camera.lookAt(p);
    camera.updateMatrixWorld();
    const radians = angle * Math.PI / 180;
    const pointer = (type, dx, dz) => canvas.dispatchEvent(Object.assign(new Event(type), {
        button: 0, pointerType: 'mouse', pointerId: 1, clientX: 400 + dx, clientY: 400 + dz
    }));
    pointer('pointerdown', 0, 0);
    pointer('pointermove', -2.4 * power * Math.sin(radians), 2.4 * power * Math.cos(radians));
    pointer('pointerup', 0, 0);
    if (ball.state !== 'moving') throw Error('Stroke input did not register');
    Object.assign(lastShot, { angle, power });
}

function advance(action) {
    const [verb, a, p] = action.split(' ');
    if (verb === 'putt' && ball.state === 'aiming') shoot(Number(a), Number(p));
    const trace = [];
    for (let i = 0; i < 15; i++) {
        frames++;
        engine.stepFrame(1 / 60);
        if (i % 3 === 2) trace.push(xyz(ball.getPosition()));
        if (sink) break;
    }
    return trace;
}

function report(trace) {
    const state = {
        ball: xyz(ball.getPosition()), velocity: xyz(ball.rigidBody.linvel()), mode: ball.state,
        strokes: ball.strokes, frames, hazards, lastShot, sink, trace,
        maxPowerDriftDegrees: round(-computeAimJitterAngle(1, frames / 60) * 180 / Math.PI),
        windmills: tiles.filter(t => t.windmill).map(t => [
            xyz(t.windmill.visuals.rotorGroup.getWorldPosition(new THREE.Vector3())),
            round(t.windmill.visuals.rotorGroup.rotation.z)
        ])
    };
    if (!frames) state.map = map;
    process.stdout.write(JSON.stringify(state) + '\n');
}

report([]);
for await (const line of createInterface({input: process.stdin})) report(advance(JSON.parse(line)));
input.dispose();
engine.dispose();
