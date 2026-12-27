// Bridge between Game Exam's JSON walls and the upstream PureScript functions.
"use strict";
const {Types, list, array} = require("./list.cjs");
const operations = require("./upstream.cjs");
const colors = Object.entries(Types).filter(([key]) => key !== "eqCube");
const cubes = Object.fromEntries(colors.map(([name, type]) => [name[0], type.value]));
const letters = new Map(colors.map(([name, type]) => [type.value, name[0]]));

function transform(action, wall) {
    const stacks = list(wall.map(col => list(Array.from(col, c => cubes[c]))));
    return array(operations[action](stacks)).map(col => array(col).map(c => letters.get(c)).join(""));
}
if (require.main === module) {
    const stream = require("node:readline").createInterface({input: process.stdin});
    stream.on("line", line => {
        const [action, walls] = JSON.parse(line);
        console.log(JSON.stringify(walls.map(wall => transform(action, wall))));
    });
}
module.exports = transform;
