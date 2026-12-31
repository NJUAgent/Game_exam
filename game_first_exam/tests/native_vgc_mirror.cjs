// Test-only preload for a loopback Showdown in the VGC simulator image.
// Feed identical orders to a second unwrapped BattleStream, including the
// server's actual PRNG seed (not the Gym reset seed). Never loaded in exams.
setImmediate(() => {
    const loaded = require.cache['/srv/pokemon-showdown/dist/sim/battle-stream.js'];
    if (!loaded) return;
    const {BattleStream} = loaded.exports;
    const assert = require('node:assert/strict');
    const write = BattleStream.prototype._writeLine;
    const mirrors = new WeakMap();

    BattleStream.prototype._writeLine = function (type, message) {
        write.call(this, type, message);
        if (type === 'start') {
            const options = JSON.parse(message);
            options.seed = this.battle.prngSeed;
            message = JSON.stringify(options);
            mirrors.set(this, {stream: new BattleStream(), inputs: 0});
        }
        const pair = mirrors.get(this);
        if (!pair) return;
        try {
            write.call(pair.stream, type, message);
            const actual = this.battle;
            const expected = pair.stream.battle;
            const events = battle => battle.log.filter(line => !line.startsWith('|t:|'));
            assert.deepEqual(events(actual), events(expected));
            assert.equal(actual.turn, expected.turn);
            assert.equal(actual.ended, expected.ended);
            assert.equal(actual.winner, expected.winner);
            assert.deepEqual(actual.prng.getSeed(), expected.prng.getSeed());
            pair.inputs++;
            if (actual.ended) {
                console.log('VGC_MIRROR_OK', pair.inputs, actual.turn, actual.log.length);
                mirrors.delete(this);
            }
        } catch (error) {
            console.error('VGC_MIRROR_FAILURE', type, pair.inputs, error.message.slice(0, 500));
            mirrors.delete(this);
        }
    };
});
