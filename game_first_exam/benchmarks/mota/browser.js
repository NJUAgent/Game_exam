const nop = () => {},
    dummy = () => new Proxy({
        style: {},
        canvas: {
            style: {},
            getContext: dummy,
            setAttribute: nop,
            getAttribute: () => null
        },
        getContext: dummy,
        children: [],
        classList: {
            add: nop,
            remove: nop
        },
        measureText: () => ({
            width: 20
        })
    }, {
        get: (t, k) => k in t ? t[k] : nop
    });
var logs = [],
    console = {
        log: nop,
        info: nop,
        debug: nop,
        warn: nop,
        error: (...a) => {
            logs.push(a.map(x => x?.stack || x).join(' '))
        }
    };
var window = globalThis,
    self = window,
    navigator = {
        userAgent: "node"
    },
    location = {
        protocol: 'file:',
        href: "",
        search: ""
    },
    screen = {
        width: 800,
        height: 600
    };
var document = {
    body: dummy(),
    getElementById: dummy,
    createElement: dummy,
    getElementsByClassName: () => [],
    getElementsByTagName: () => [dummy()],
    documentElement: dummy(),
    addEventListener: nop
};
var localStorage = {
        getItem: () => null,
        setItem: nop,
        removeItem: nop
    },
    Image = function() {
        return dummy()
    },
    requestAnimationFrame = nop;
var queue = [],
    clock = 0,
    uid = 1,
    live = new Set();

function timer(f, d, interval) {
    let job = {
        id: uid++,
        at: clock + (Number(d) || 0),
        f,
        interval
    };
    live.add(job.id);
    queue.push(job);
    return job.id
}
var setTimeout = (f, d) => timer(f, d, 0),
    setInterval = (f, d) => timer(f, d, Math.max(Number(d) || 0, 1)),
    clearTimeout = id => live.delete(id),
    clearInterval = clearTimeout;

function flush() {
    for (let i = 0; queue.length; i++) {
        if (i > 5000) throw Error("timer cycle " + queue.map(j => j.f.toString().slice(0, 60)));
        queue.sort((a, b) => a.at - b.at || a.id - b.id);
        let j = queue.shift();
        if (!live.has(j.id)) continue;
        clock = j.at;
        if (j.interval) {
            j.at += j.interval;
            queue.push(j)
        } else live.delete(j.id);
        j.f();
    }
}
