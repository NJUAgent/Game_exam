// Each order requests one native intent. Shared commands exist only with a third source.
module.exports.loop = function () {
    const [order, a, b] = Memory.command.split(" ");
    const spawn = Object.values(Game.spawns)[0];
    if (order === "spawn-A" || order === "spawn-B")
        spawn.spawnCreep([WORK, CARRY, MOVE], order.slice(-1));
    const sources = spawn.room.find(FIND_SOURCES).sort((x, y) => x.pos.x - y.pos.x);
    const shared = sources.length === 3 ? sources[1] : null;
    const site = shared && spawn.room.find(FIND_MY_CONSTRUCTION_SITES)[0];
    for (const [name, action, source] of [["A", a, sources[0]], ["B", b, sources[sources.length - 1]]]) {
        const worker = Game.creeps[name];
        if (!worker || worker.spawning) continue;
        if (action === "to-source") worker.moveTo(source);
        if (action === "harvest") worker.harvest(source);
        if (action === "to-spawn") worker.moveTo(spawn);
        if (action === "deposit") worker.transfer(spawn, RESOURCE_ENERGY);
        if (action === "to-controller") worker.moveTo(worker.room.controller);
        if (action === "upgrade") worker.upgradeController(worker.room.controller);
        if (action === "to-shared" && shared) worker.moveTo(shared);
        if (action === "harvest-shared" && shared) worker.harvest(shared);
        if (action === "to-site" && site) worker.moveTo(site);
        if (action === "build" && site) worker.build(site);
    }
};
