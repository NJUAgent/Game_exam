const fs = require('fs'),
    path = require('path'),
    vm = require('vm');
const base = process.env.MOTA_PATH || '/opt/mota';
const crypto = require('node:crypto');
const pins = require('./sources.json');

function src(filename) {
    const buf = fs.readFileSync(path.join(base, filename));
    if (crypto.createHash('sha256').update(buf).digest('hex') !== pins[filename]) {
        throw Error('Mismatched H5 dependency: ' + filename);
    }
    return buf.toString('utf8');
}
// Drive the original replay checker with a deterministic browser clock.
// Audio, display and persistence are inert. Do not expose Node APIs to scripts.
const ctx = vm.createContext({});
const run = (code, name) => vm.runInContext(code, ctx, {
    filename: name,
    displayErrors: false
});
run(fs.readFileSync(path.join(__dirname, 'browser.js'), 'utf8'), 'browser.js');
for (const file of ['lz-string.min.js', 'priority-queue.min.js', 'main.js', 'project.min.js', 'libs.min.js', 'floors.min.js']) {
    run(src(file), file);
    if (file === 'project.min.js') run("main.mode='play';main.replayChecking=true;Object.assign(main,data_a1e2fb4a_e986_4524_b0da_9b7ba7c0874d.main);", 'setup')
}
run(fs.readFileSync(path.join(__dirname, 'boot.js'), 'utf8'), 'boot.js');
const {
    core,
    flush
} = ctx;
const s = core.status;
s.replay.pausing = true;
let ending = null,
    pending = null,
    messages = [],
    rejected = false;
core.events.win = core.win = reason => {
    ending = reason || 'win'
};
core.events.lose = core.lose = () => {
    ending = 'loss'
};
core.control._replay_error = () => {
    rejected = true
};

// Present an actual choice to the player, then resume the upstream handler
// on the next decision. Never transfer condition expressions or event code.
const offer = core.events._action_choices;
core.events._action_choices = function(data, x, y, prefix) {
    const playing = core.isReplaying;
    core.isReplaying = () => false;
    try {
        offer.call(this, data, x, y, prefix);
    } finally {
        core.isReplaying = playing;
    }
};

function clean(text) {
    return String(text || '').replace(/[\t\r\b]\[[^\]]*\]|\\[ifgdrtz]\[[^\]]*\]/g, '').trim();
}
core.ui.drawChoices = (text, choices) => {
    pending = {
        text,
        choices
    }
};
const showText = core.events._action_text;
core.events._action_text = function(data, x, y, prefix) {
    if (data.text) messages.push(clean(core.replaceText(data.text, prefix)).slice(0, 400));
    return showText.call(this, data, x, y, prefix);
};

function available(choice) {
    // Only automation and resume are needed from the browser's help panel.
    // Online rankings, settings and attribute-to-HP conversions are disabled.
    if (pending.choices[0].text.includes('游戏特性')) {
        return [4, 6].includes(pending.choices.indexOf(choice));
    }
    if (pending.text?.includes('选择要提交的榜单')) return choice === pending.choices[0];
    return !choice.need || !!core.calValue(choice.need);
}
const valid = /^(?:up|left|down|right|turn|help|move:(?:[0-9]|1[0-2]):(?:[0-9]|1[0-2])|choices:(?:[0-9]|1[0-5])|fly:MT(?:[0-9]|[1-4][0-9]|50)|item:(?:centerFly|earthquake|upFly|downFly|bomb|pickaxe|bigKey|superPotion))$/;

function step(action) {
    if (ending || !valid.test(action)) return false;
    rejected = false;
    messages = [];
    if (pending) {
        if (!action.startsWith('choices:')) return false;
        const index = Number(action.slice(8));
        const choice = pending.choices[index];
        if (!choice || !available(choice)) return false;
        const menu = pending;
        pending = null;
        core.events.__action_choices_replaying(menu, String(index));
    } else {
        if (action.startsWith('choices:')) return false;
        if (action.startsWith('fly:')) {
            const target = action.slice(4);
            // The browser's floor selector excludes forbidden destinations.
            // The native path test assumes stairs exist along the route.
            // Check eligibility first, then leave traversal to the engine.
            if (!core.hasVisitedFloor(target) || !s.maps[target]?.canFlyTo ||
                !s.maps[s.floorId]?.canFlyFrom) return false;
        }
        if (action.startsWith('move:')) {
            const [, x, y] = action.split(':').map(Number);
            if (core.canMoveDirectly(x, y) < 0) return false;
        }
        if (!core.control._doReplayAction(action)) return false;
    }
    flush();
    return !rejected;
}

function observe(accepted) {
    const h = s.hero;
    const grid = core.getMapArray();
    const tiles = {};
    for (const n of new Set(grid.flat())) {
        if (!n) continue;
        const {
            id,
            cls
        } = core.maps.getBlockByNumber(n).event;
        const tile = tiles[n] = {
            id,
            cls
        };
        if (cls === 'items') tile.name = core.material.items[id]?.name;
        if (cls?.startsWith('enemy') && core.hasItem('book')) {
            const {
                name,
                hp,
                atk,
                def,
                money,
                special
            } = core.material.enemys[id];
            Object.assign(tile, {
                name,
                hp,
                atk,
                def,
                money,
                special
            });
        }
    }
    return {
        floor: s.floorId,
        hero: {
            ...h.loc,
            hp: h.hp,
            atk: h.atk,
            def: h.def,
            money: h.money,
            items: {
                ...h.items.constants,
                ...h.items.tools
            }
        },
        grid,
        tiles,
        visited: core.floorIds.filter(f => core.hasVisitedFloor(f)),
        accepted,
        ending,
        messages: messages.slice(-6),
        menu: pending ? {
            prompt: clean(pending.text),
            choices: pending.choices.map(choice =>
                ({
                    text: clean(choice.text),
                    available: available(choice)
                }))
        } : null
    };
}

function output(accepted) {
    if (s.hero.flags.addhp || s.hero.flags.开启特性) throw Error('Non-standard mode');
    const err = ctx.logs.find(line => line.includes('Error:'));
    if (err) throw Error(err.slice(0, 350));
    ctx.logs.length = 0;
    process.stdout.write(JSON.stringify(observe(accepted)) + '\n');
}
output(true);
require('node:readline').createInterface({
    input: process.stdin
}).on('line', action => output(step(action)));
