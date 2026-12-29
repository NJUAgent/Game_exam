// Runs inside the upstream game's closure. Only trusted code runs in this page.
let setTimeout = window.setTimeout.bind(window);
let clearTimeout = window.clearTimeout.bind(window);
let setInterval = window.setInterval.bind(window);
let clearInterval = window.clearInterval.bind(window);

function gameExamClock() {
    // Advance only the native game timers, not browser networking or paint.
    const timers = new window.Map();
    let id = 0;
    let now = 0;
    function schedule(callback, delay, repeat) {
        const key = ++id;
        timers.set(key, {callback, due: now + delay, repeat});
        return key;
    }
    setTimeout = (fn, delay = 0) => schedule(fn, delay, 0);
    setInterval = (fn, delay) => schedule(fn, delay, delay);
    clearTimeout = clearInterval = key => timers.delete(key);
    return {
        reset() { timers.clear(); now = 0; },
        time: () => now,
        advance(ms, terminal) {
            const end = now + ms;
            while (!terminal()) {
                let next;
                for (const entry of timers) {
                    if (entry[1].due <= end && (!next || entry[1].due < next[1].due)) next = entry;
                }
                if (!next) break;
                const [key, timer] = next;
                now = timer.due;
                if (timer.repeat) timer.due += timer.repeat;
                else timers.delete(key);
                timer.callback();
            }
            if (!terminal()) now = end;
        },
    };
}

window.startGameExam = ({family, level, filename, source, seed}) => {
    const bonus = level === null;
    const overlay = family === "pointers" || family === "lasers";
    const soccer = family === "soccer";
    const ms = family === "labryinth" ? 45 : soccer ? 25 : 0;
    // Edits can introduce timers even in originally turn-based rooms.
    const clock = gameExamClock();
    let exited = false;
    let dead = false;
    let goal = false;
    let vm;
    let robotTurns = 0;
    // No soundtrack, network sharing, or presentation delay between turns.
    Sound = function () {
        this.playTrackByName = () => {};
        this.playSound = name => {
            if (bonus && name === "complete") exited = true;
            if (name === "hurt") dead = true;
        };
    };
    ROT.Display.prototype.fadeIn = function (map, speed, callback) {
        this.errors = [];
        this.clear();
        callback();
    };
    if (soccer) {
        const write = ROT.Display.prototype.writeStatus;
        ROT.Display.prototype.writeStatus = function (message) {
            const ball = game.map.getDynamicObjects().find(obj => obj.getType() === "ball");
            if (/^GO+A+L!$/.test(message) && ball?.getX() === 42 && ball.getY() >= 12 && ball.getY() <= 14) goal = true;
            return write.call(this, message);
        };
    }

    const game = new Game(false, level ?? 1);
    game._levelFileNames = Array(level ?? 1);
    game._levelFileNames[(level ?? 1) - 1] = filename;
    game._levels = {["levels/" + filename]: source};
    const getLevel = game._getLevel.bind(game);
    game._getLevel = (number, reset, advancing) => {
        if (bonus) return game._getLevelByPath("levels/" + filename);
        if (advancing && number === level + 1) {
            // Only reached after the native exit collision and onExit checks.
            exited = true;
            return;
        }
        getLevel(number, reset, advancing);
    };
    const initIframe = game.initIframe.bind(game);
    game.initIframe = jquery => {
        const frame = initIframe(jquery);
        frame.Math.random = () => ROT.RNG.getUniform();
        return frame;
    };
    game._restartLevel = () => {}; // one attempt, including callback deaths
    ROT.RNG.setSeed(seed);
    game._initialize();

    const directions = {U:"up", D:"down", L:"left", R:"right", W:"rest", Q:"funcPhone"};
    const point = obj => [obj.getX(), obj.getY()];
    function roomOf(obj) {
        const row = Math.floor((obj.getY() - 2) / 4);
        const col = Math.round((obj.getX() - (row % 2 ? 8 : 5)) / 7);
        return [col, row];
    }
    const snapshot = () => {
        const map = game.map;
        if (vm?.failed() || !map.getPlayer() || map._callbackValidationFailed || game.display.errors.length) {
            throw new Error("Native level execution failed: " + game.display.errors.join(" "));
        }
        const player = map.getPlayer();
        const robot = map.getDynamicObjects().find(obj => obj.getType() === "robot");
        const state = {
            board: Array.from({length: map.getHeight()}, (_, y) =>
                Array.from({length: map.getWidth()}, (_, x) => map.getObjectTypeAt(x, y))),
            inventory: game.inventory.slice(),
            player: [player.getX(), player.getY()],
            robot: robot ? [robot.getX(), robot.getY()] : null,
            robot_turns: robotTurns,
            message: map._status,
            exited: exited && !dead,
        };
        state.dead = dead;
        if (bonus || family === "pointers") {
            state.objects = map.getDynamicObjects().map(obj => [...point(obj), obj.getType()]);
        }
        if (ms) state.game_ms = clock.time();
        if (overlay && vm) state.drawing = vm.drawing;
        if (soccer) state.goal = goal;
        if (family === "pointers") {
            state.room = roomOf(player);
        }
        if (family === "lasers") {
            const canvas = game.display.getContainer();
            state.canvas = [canvas.width, canvas.height];
            state.color = player.getColor();
            // The native display reveals geometry, not the hidden creation order.
            state.lasers = map._getLines().map(line => [
                line.start, line.end, null,
            ]).sort((a, b) => a[0][0] - b[0][0] || a[0][1] - b[0][1]);
        }
        return state;
    };
    window.gameExam = {
        ready: () => !!game.map.getPlayer() || game.display.errors.length > 0,
        snapshot,
        async edit(editedSource, functions, snippets) {
            const compile = await window.examVM;
            const init = game.initIframe.bind(game);
            game.initIframe = jquery => {
                const frame = init(jquery);
                // New realm for each of the two dummy validations and real start.
                frame.examStart = () => {
                    vm = compile(functions, () => ROT.RNG.getUniform());
                };
                frame.examSlot = (id, ...args) => {
                    if (family.startsWith("robot-")) robotTurns++;
                    return vm.invoke(id, ...args);
                };
                return frame;
            };
            clock.reset();
            ROT.RNG.setSeed(seed);
            game.editor.loadCode(editedSource);
            // Only fixed wrappers enter the browser. Apply the upstream banned-word
            // checks to the actual snippets as well as the native dummy-map checks.
            game._evalLevelCode(game.editor.getCode(), snippets.join("\n"));
            return snapshot();
        },
        async move(command) {
            const map = game.map;
            const player = map.getPlayer();
            if (!ms || command !== "W") player.move(directions[command], true);
            clock.advance(ms || 25, () => exited || dead || vm.failed());
            return snapshot();
        },
        image() {
            game.display._tick();
            const board = game.display.getContainer();
            if (!overlay) return board.toDataURL("image/png").split(",")[1];
            const picture = document.createElement("canvas");
            picture.width = board.width;
            picture.height = board.height;
            const ctx = picture.getContext("2d");
            ctx.drawImage(board, 0, 0);
            ctx.drawImage(document.getElementById("drawingCanvas"), 0, 0);
            return picture.toDataURL("image/png").split(",")[1];
        },
    };
};
