// Loaded inside the pinned game closure. Input goes through Wander's listeners.
function installControls() {
    const codes = {w: "KeyW", a: "KeyA", s: "KeyS", d: "KeyD", j: "Space", g: "ShiftLeft"};
    let held = "";
    let frame = 0;
    const visited = [0];
    const hits = [0];
    const title = document.querySelector(".t").getAnimations()[0];
    if (title) title.pause();

    // A headless tab has no physical cursor. Acknowledge capture so that the
    // original mouse listener receives relative movement.
    c.requestPointerLock = () => {
        Object.defineProperty(document, "pointerLockElement", {value: c});
        document.dispatchEvent(new Event("pointerlockchange"));
    };

    function input([dx, dy, keys, frames]) {
        if (document.pointerLockElement !== c) throw new Error("Wander lost pointer lock");
        document.dispatchEvent(new MouseEvent("mousemove", {movementX: dx, movementY: dy}));
        for (const [key, code] of Object.entries(codes)) {
            const down = keys.includes(key);
            if (held.includes(key) !== down) {
                document.dispatchEvent(new KeyboardEvent(down ? "keydown" : "keyup", {code}));
            }
        }
        held = keys;
        for (let i = 0; i < frames; i++) {
            // Same native scene update as the page's animation loop.
            be(di, node => De(node, 1 / 60, di));
            Le(di);
            frame++;
            if (ui.checkpoint() === visited.length) {
                visited.push(ui.checkpoint());
                hits.push(frame);
            }
        }
    }

    window.playInputs = actions => {
        actions.forEach(input);
        if (title) title.currentTime = frame * 1000 / 60;
        Fi();
        return {...ui.snapshot(), frame, visited: [...visited], hits: [...hits]};
    };
}
installControls();
