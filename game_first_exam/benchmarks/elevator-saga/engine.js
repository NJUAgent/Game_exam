/* Drive the upstream browser engine with a fixed clock and a seeded random stream. */
const TICKS_PER_STEP = 15;
const DT = 1 / 60;

function seedRandom(seed) {
    // Mulberry32. Seed before lodash loads: it captures Math.random.
    Math.random = () => {
        seed = (seed + 0x6d2b79f5) >>> 0;
        let value = Math.imul(seed ^ (seed >>> 15), seed | 1);
        value ^= value + Math.imul(value ^ (value >>> 7), value | 61);
        return ((value ^ (value >>> 14)) >>> 0) / 4294967296;
    };
    return () => seed;
}

function createEpisode(challenge, randomState, setupView = () => {}) {
    const world = createWorldCreator().createWorld(challenge.options);
    let result = null;
    let ticks = 0;
    setupView(world);
    world.on("stats_changed", () => {
        result = challenge.condition.evaluate(world);
        world.challengeEnded = result !== null;
    });
    world.init();

    function observe() {
        return {
            simulated_seconds: world.elapsedTime,
            transported: world.transportedCounter,
            moves: world.moveCount,
            max_wait_s: world.maxWaitTime,
            avg_wait_s: world.avgWaitTime,
            outcome: result === null ? "running" : result ? "won" : "lost",
            floors: world.floors.map(floor => ({
                up: Boolean(floor.buttonStates.up),
                down: Boolean(floor.buttonStates.down),
            })),
            elevators: world.elevatorInterfaces.map(elevator => ({
                floor: elevator.currentFloor(),
                direction: elevator.destinationDirection(),
                queue: elevator.destinationQueue,
                pressed: elevator.getPressedFloors(),
                load_factor: elevator.loadFactor(),
                capacity: elevator.maxPassengerCount(),
                up: elevator.goingUpIndicator(),
                down: elevator.goingDownIndicator(),
            })),
        };
    }

    function step(action) {
        action.split(";").forEach((command, index) => {
            if (command === "-") return;
            const [indicators, queue] = command.split(":");
            const elevator = world.elevatorInterfaces[index];
            elevator.goingUpIndicator(indicators[0] === "1");
            elevator.goingDownIndicator(indicators[1] === "1");
            elevator.destinationQueue = queue ? queue.split(",").map(Number) : [];
            elevator.checkDestinationQueue();
        });
        for (let i = 0; i < TICKS_PER_STEP && result === null; i++) {
            world.update(DT);
            ticks++;
        }
        world.updateDisplayPositions();
        world.trigger("stats_display_changed");
    }

    function snapshot() {
        return {
            observation: observe(),
            audit: {
                ticks,
                rng: randomState(),
                cars: world.elevators.map(car => [car.y, car.destinationY, car.velocityY]),
                users: world.users.map(user => [
                    user.currentFloor, user.destinationFloor, user.spawnTimestamp,
                    user.weight, world.elevators.indexOf(user.parent), user.done,
                ]),
            },
        };
    }

    return {step, snapshot, world};
}

if (typeof module !== "undefined" && require.main === module) {
    const fs = require("node:fs");
    const path = require("node:path");
    const vm = require("node:vm");
    const [, , nativeRoot, number, seed] = process.argv;
    const randomState = seedRandom(Number(seed));
    // The VM loads trusted, pinned browser scripts only. Agent inputs are route strings.
    const context = vm.createContext({
        Math, console: {log() {}, warn() {}}, randomState, TICKS_PER_STEP, DT,
    });
    context.self = context;
    for (const file of [
        "libs/lodash.min.js", "libs/riot.js", "libs/unobservable.js", "base.js",
        "movable.js", "floor.js", "user.js", "elevator.js", "interfaces.js", "world.js", "challenges.js",
    ]) {
        vm.runInContext(fs.readFileSync(path.join(nativeRoot, file), "utf8"), context, {filename: file});
    }
    // Define the bridge in the browser-script context for access to upstream globals.
    vm.runInContext(createEpisode.toString(), context);
    const episode = context.createEpisode(context.challenges[Number(number) - 1], randomState);
    function emit() {
        process.stdout.write(JSON.stringify(episode.snapshot()) + "\n");
    }
    emit();
    require("node:readline").createInterface({input: process.stdin, crlfDelay: Infinity}).on("line", action => {
        episode.step(action);
        emit();
    });
}
