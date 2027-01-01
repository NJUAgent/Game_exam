// Trusted simulator only. Run the upstream game_step session over a private pipe.
// No game server port, browser or state is made accessible to the agent.
import {createHash} from 'node:crypto';
import {once} from 'node:events';
import {createInterface} from 'node:readline';
import {readFile} from 'node:fs/promises';
import {createGameServer} from '/opt/gtagym/scripts/serve-game.mjs';
import {GameError, GameSession} from '/opt/gtagym/scripts/game-mcp/session.mjs';
import {runEpisode} from '/opt/gtagym/scripts/server-eval/episode.mjs';
import {loadConfig} from '/opt/gtagym/scripts/game-mcp/config.mjs';
import {actionSchema} from '/opt/gtagym/scripts/game-mcp/tools.mjs';
import {selectFullTasks} from '/opt/gtagym/scripts/server-eval/full-selection.mjs';

const [task, seed, output, renderer] = process.argv.slice(2);
if (!['cpu', 'gpu'].includes(renderer)) throw Error('Expected one fixed GTAGym renderer');
const read = async file => JSON.parse(await readFile('/opt/gtagym/' + file, 'utf8'));
const all = selectFullTasks(await read('configs/benchmark150.json'),
                            Object.keys((await read('tasks/instructions.json')).instructions));
const index = all.indexOf(task);
const limit = /^c1[01]-/.test(task) ? 20 : 300;
if (index < 0 || Number(seed) !== 1234 + (limit === 20 ? 0 : index)) {
    throw Error('Invalid GTAVBench catalog position or seed');
}

const server = createGameServer();
let session;
let rounds = 0;

// Use native replay fields, excluding clock origins, the per-process UUID and render timing.
function fingerprint(state) {
    const {stateVersion, taskId, active, complete, failed, elapsed, maxDuration, mode,
           paused, actor, mousePosition, viewport, replayState, staticTask} = state;
    if (stateVersion !== 2 || taskId !== task) throw Error('Unexpected native environment');
    // Pin the observed zero-time task, actual instruction, input state and viewport.
    // Ignore transient city animation and wall-clock loading before the first turn.
    if (rounds === 0) {
        return createHash('sha256').update(JSON.stringify([
            stateVersion, taskId, session.options.seed, active, complete, failed, elapsed,
            viewport.width, viewport.height, [...session.env.heldKeys], [...session.env.heldButtons],
            session.options.instruction,
        ])).digest('hex');
    }
    return createHash('sha256').update(JSON.stringify({
        seed: Number(seed), rounds, stateVersion, taskId, active, complete, failed, elapsed,
        maxDuration, mode, paused, actor, mousePosition, viewport, replayState, staticTask,
        keys: [...session.env.heldKeys], buttons: [...session.env.heldButtons],
    })).digest('hex');
}

function send(data) {
    process.stdout.write(JSON.stringify(data) + '\n');
}

async function publish(snapshot) {
    const {outcome, done} = snapshot.metadata;
    if (!['active', 'success', 'failure', 'round_limit'].includes(outcome) ||
        done !== (outcome !== 'active') || !snapshot.image) {
        throw Error(session.startError?.message || session.result?.error || 'Invalid native observation');
    }
    const state = done ? session.result.final : await session.env.state();
    if (state.complete !== (outcome === 'success') || state.failed !== (outcome === 'failure') ||
        (done && (session.result.rounds !== rounds || session.result.success !== state.complete)) ||
        (outcome === 'round_limit' && rounds !== limit)) {
        throw Error('Inconsistent native verdict');
    }
    // ServerEnvironment verifies WebGL on launch and again on the loaded Babylon scene.
    const name = session.env.gpu?.renderer;
    if (session.env.selectedRenderer !== renderer || !name ||
        !(renderer === 'gpu' ? /nvidia/i : /swiftshader/i).test(name)) {
        throw Error('Unexpected GTAGym renderer: ' + name);
    }
    send({outcome, rounds, digest: fingerprint(state), image: snapshot.image,
          renderer, renderer_name: name});
}

try {
    server.listen(0, '127.0.0.1');
    await once(server, 'listening');
    const config = await loadConfig(['--task', task, '--seed', seed, '--output', output,
        '--renderer', renderer, '--quality', 'low', '--clock-mode', 'stepped', '--language', 'en',
        '--max-rounds', String(limit), '--max-action-seconds', '1', '--video-fps', '1',
        '--url', 'http://127.0.0.1:' + server.address().port + '/']);
    // JSON play receives the catalog goal as text. Do not overlay it a second time.
    const options = process.env.GAME_DIRECT_VIEW === 'direct_vlm' ? {
      episodeRunner: args => runEpisode({...args, observationTransform: null,
        metadata: {...args.metadata, instructionMode: 'text', instructionPresentation: null}})
    } : {};
    session = new GameSession(config, options);
    let current = await session.observe();
    await publish(current);
    for await (const line of createInterface({input: process.stdin, crlfDelay: Infinity})) {
        const action = JSON.parse(line);
        if (action === null) break;
        if (!actionSchema.safeParse(action).success) {
            send({rejected: true});
            continue;
        }
        try {
            current = await session.step({request_id: 's' + rounds,
                observation_id: current.metadata.observation_id, action});
        } catch (err) {
            if (!(err instanceof GameError && err.code === 'INVALID_ACTION')) throw err;
            send({rejected: true});
            continue;
        }
        rounds++;
        await publish(current);
    }
} finally {
    await session?.close();
    server.closeAllConnections();
    server.close();
}
