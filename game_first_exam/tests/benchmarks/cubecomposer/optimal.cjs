// Prove each joint minimum using the same walls and transformers as the simulator.
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const transform = require("../../../benchmarks/cubecomposer/engine.cjs");
const sets = require("../../../benchmarks/cubecomposer/levels.json");

function shorter({initial, target, actions, minimum}) {
    const wanted = target.map(wall => wall.join("."));
    const visited = new Set([JSON.stringify(initial)]);
    let frontier = [initial];
    for (let distance = 1; distance < minimum; ++distance) {
        const next = [];
        for (const walls of frontier) {
            candidate: for (const op of actions) {
                const state = [];
                let match = true;
                for (let i = 0; i < walls.length; ++i) {
                    const wall = transform(op, walls[i]);
                    // No transformer creates a new column. A shorter wall cannot recover.
                    if (wall.length < target[i].length || wall.some(s => s.length > 16)) continue candidate;
                    if (wall.join(".") !== wanted[i]) match = false;
                    if (!match && distance === minimum - 1) continue candidate;
                    state.push(wall);
                }
                if (match) return distance;
                const key = JSON.stringify(state);
                if (!visited.has(key)) {
                    visited.add(key);
                    next.push(state);
                }
            }
        }
        frontier = next;
    }
    return null;
}

for (const [family, defaults] of Object.entries(sets)) {
    const task = path.resolve(__dirname, "../../../tasks/cubecomposer", "cubecomposer-" + family + "-i01-standard");
    const file = path.join(task, "environment/sim/levels.json");
    const local = fs.existsSync(file);
    const levels = local ? require(file)[family] : defaults;
    const route = require(path.join(task, "solution/route.json")).slice();
    assert.equal(levels.length, 4);
    for (const level of levels) {
        const {initial, target, actions, minimum} = level;
        assert.notDeepEqual(initial, target);
        let state = initial;
        for (let i = 0; i < minimum; ++i) {
            const op = route.shift();
            assert.ok(actions.includes(op));
            state = state.map(wall => transform(op, wall));
            assert.ok(state.every(wall => wall.every(stack => stack.length <= 16)));
        }
        assert.deepEqual(state, target);
        assert.equal(shorter(level), null, family);
        const individual = [];
        if (local) {
            for (let i = 0; i < initial.length; ++i) {
                const length = shorter({...level, initial: [initial[i]], target: [target[i]]});
                assert.ok(length !== null && length < minimum);
                individual.push(length);
            }
        }
        console.log(family, minimum, individual.join(","));
    }
    assert.equal(route.length, 0);
}
