// The inspected level and native validators stay in Chromium. Player code only
// executes inside QuickJS/WASM. Never interpolate it into the level or DOM.
import {newQuickJSWASMModuleFromVariant, newVariant} from "quickjs-emscripten-core";
import release from "@jitl/quickjs-wasmfile-release-sync";
import wasmBinary from "@jitl/quickjs-wasmfile-release-sync/wasm";

const methods = {
    map: "getWidth getHeight getPlayer getDynamicObjects countObjects placeObject placePlayer createFromGrid " +
        "setSquareColor defineObject getObjectTypeAt getAdjacentEmptyCells startTimer timeout writeStatus " +
        "isStartOfLevel getCanvasContext getCanvasCoords getRandomColor createLine overrideKey getRandomInt",
    player: "getX getY getColor getLastMoveDirection setColor atLocation move killedBy hasItem removeItem setPhoneCallback",
    object: "getX getY getType isDestroyed giveItemTo move canMove findNearest setTarget",
    canvas: "beginPath moveTo lineTo stroke fill arc fillRect closePath",
};
for (const key in methods) methods[key] = methods[key].split(" ");

// Serialized into the VM. A persistent facade lets callbacks close over locals
// and attach their own data to the same robot on successive turns.
function guest(send, api) {
    const handles = new Map(), callbacks = [], ids = new WeakMap(), lists = new Map();
    function encode(key, value) {
        if (ids.has(value)) return {$ref: ids.get(value)};
        if (typeof value === "function") return {$fn: callbacks.push(value) - 1};
        return value;
    }
    function decode(key, value) {
        if (value && Number.isInteger(value.$list)) {
            if (value.items) lists.set(value.$list, value.items);
            return lists.get(value.$list);
        }
        if (!value || !value.$type) return value;
        const id = value.$ref;
        if (!handles.has(id)) {
            const obj = {};
            handles.set(id, obj);
            ids.set(obj, id);
            for (const name of api[value.$type]) obj[name] = (...args) => call(id, name, args);
            if (value.$type === "canvas") {
                for (const name of ["lineWidth", "strokeStyle", "fillStyle"]) {
                    Object.defineProperty(obj, name, {set: v => call(id, name, [v])});
                }
            }
            if (value.$type === "object") {
                Object.defineProperty(obj, "target", {get: () => call(id, "target", [])});
            }
        }
        return handles.get(id);
    }
    function call(id, name, args) {
        const reply = JSON.parse(send(JSON.stringify([id, name, args], encode)), decode);
        if (!reply.ok) throw Error("Invalid native operation: " + name);
        return reply.value;
    }
    Math.random = () => call(0, "random", []);
    globalThis.Date = undefined;
    const slots = globalThis.slots;
    return wire => {
        const [slot, args] = JSON.parse(wire, decode);
        const fn = slot < 0 ? callbacks[-1 - slot] : slots[slot];
        return JSON.stringify(fn(...args) ?? null, encode);
    };
}

window.examVM = newQuickJSWASMModuleFromVariant(newVariant(release, {wasmBinary})).then(QJS => {
    return function compile(sources, random) {
        const runtime = QJS.newRuntime();
        runtime.setMemoryLimit(16 * 1024 * 1024);
        runtime.setMaxStackSize(256 * 1024);
        let deadline, calls, depth = 0, invalid = false;
        const drawing = [];
        const expired = () => (invalid ||= performance.now() > deadline);
        runtime.setInterruptHandler(expired);
        const vm = runtime.newContext();
        const objects = [], ids = new WeakMap(), lists = new Map();
        function expose(obj, type) {
            if (obj == null) return null;
            if (!ids.has(obj)) ids.set(obj, objects.push({obj, type}) - 1);
            return {$ref: ids.get(obj), $type: type};
        }
        function pass(obj) {
            if (obj && typeof obj.getX === "function") return expose(obj, obj.getType ? "object" : "player");
            if (obj && typeof obj.getWidth === "function") return expose(obj, "map");
            if (obj && typeof obj.beginPath === "function") return expose(obj, "canvas");
            if (Array.isArray(obj)) return obj.map(pass);
            return obj;
        }
        function revive(key, value) {
            if (["__proto__", "constructor", "prototype"].includes(key)) throw Error("private key");
            if (Number.isInteger(value?.$ref)) {
                const {obj, type} = objects[value.$ref];
                if (type !== "object" && type !== "player") throw Error("invalid object reference");
                return obj;
            }
            if (Number.isInteger(value?.$fn) && value.$fn >= 0) {
                const slot = -1 - value.$fn;
                return (...args) => invoke(slot, ...args);
            }
            return value;
        }
        function dispatch([id, name, args]) {
            if (name === "random") return random();
            const {obj, type} = objects[id];
            if (!Array.isArray(args) || args.length > 8) throw Error("bad arguments");
            if (type === "object" && name === "target") return pass(obj.target);
            if (type === "canvas" && ["strokeStyle", "fillStyle", "lineWidth"].includes(name)) {
                if (!["number", "string"].includes(typeof args[0])) throw Error("invalid style");
                obj[name] = args[0];
                return;
            }
            if (!methods[type].includes(name)) throw Error("unknown method");
            if (type === "canvas") {
                if (!args.every(Number.isFinite) || drawing.length >= 1024) throw Error("invalid drawing");
                drawing.push([name, args, obj.strokeStyle, obj.fillStyle]);
            }
            if (["startTimer", "timeout"].includes(name) && (!Number.isFinite(args[1]) || args[1] < 25)) {
                throw Error("invalid native timer");
            }
            if (name === "defineObject" && (!/^[A-Za-z][A-Za-z0-9]*$/.test(args[0]) ||
                ("interval" in args[1] && (!Number.isFinite(args[1].interval) || args[1].interval < 100)))) {
                throw Error("bad definition");
            }
            if (name === "writeStatus" && typeof args[0] !== "string") throw Error("expected text");
            return pass(obj[name](...args));
        }
        const rpc = vm.newFunction("rpc", arg => {
            try {
                const wire = vm.getString(arg);
                if (wire.length <= 16384 && ++calls <= 4096 && !expired()) {
                    const value = dispatch(JSON.parse(wire, revive));
                    return vm.newString(JSON.stringify({ok: true, value}));
                }
                invalid = true;
            } catch { /* Do not return host exceptions or objects to the guest. */ }
            return vm.newString('{"ok":false}');
        });
        vm.setProp(vm.global, "rpc", rpc);
        rpc.dispose();
        let run;
        function unwrap(result) {
            if (result.error || expired()) {
                result.dispose();
                invalid = true;
                throw Error("JavaScript edit failed");
            }
            return result.value;
        }
        function invoke(slot, ...args) {
            if (depth === 0) {
                deadline = performance.now() + 2000;
                calls = 0;
            }
            if (invalid || depth >= 8) throw Error("invalid callback");
            // Pointers passes the same shuffled array to every pair. Transfer
            // it once per level start; preserve identity inside the guest.
            const argumentsForGuest = args.map(arg => {
                if (slot < 0 || !Array.isArray(arg)) return pass(arg);
                if (lists.has(arg)) return {$list: lists.get(arg)};
                const index = lists.size;
                lists.set(arg, index);
                return {$list: index, items: pass(arg)};
            });
            const wire = vm.newString(JSON.stringify([slot, argumentsForGuest]));
            depth++;
            try {
                const result = unwrap(vm.callFunction(run, vm.undefined, wire));
                try {
                    const text = vm.getString(result);
                    if (text.length > 16384) throw Error("oversize callback result");
                    return JSON.parse(text, revive);
                } finally { result.dispose(); }
            } finally { depth--; wire.dispose(); }
        }
        deadline = performance.now() + 2000;
        // Compile each region independently, never in the browser's JS engine.
        const code = `globalThis.slots = [${sources.join(",\n")}]; (${guest})(rpc, ${JSON.stringify(methods)})`;
        run = unwrap(vm.evalCode(code, "edit.js"));
        return {invoke, drawing, failed: () => invalid};
    };
});
