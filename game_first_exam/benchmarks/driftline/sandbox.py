"""QuickJS subprocess, no Python or OS bindings."""

import json
import resource
import sys

import quickjs

resource.setrlimit(resource.RLIMIT_AS, (256 * 1024**2,) * 2)
resource.setrlimit(resource.RLIMIT_CPU, (45, 46))
ctx = quickjs.Context()
ctx.set_memory_limit(32 * 1024**2)
ctx.set_max_stack_size(512 * 1024)
ctx.set_time_limit(0.1)
ctx.eval("globalThis.Date=undefined; Math.random=undefined;")
print("runtime_ready", flush=True)
bundle = json.loads(sys.stdin.buffer.readline())
ctx.eval(bundle["driver.js"])
ctx.eval("const paramsFromFile=" + json.dumps(bundle.get("params.json", {})) + ";")
ctx.eval("const actionsFromFile=" + json.dumps(bundle.get("actions.json", [])) + ";")
step = ctx.eval("""(()=>{
 let rgb = "";
 return (tick,next) => {
   if (next) rgb = next;
   return JSON.stringify(act({tick,width:960,height:540,rgb},paramsFromFile,actionsFromFile));
 };
})()""")
want = ctx.eval(
    """tick => typeof wantsFrame === "function" ? !!wantsFrame(tick) : tick % 10 === 0"""
)
print("ready", flush=True)
ctx.set_time_limit(0.01)
table = bytes(range(1, 256)) + b"\x00"
frames = 0
while True:
    line = sys.stdin.buffer.readline()
    if not line:
        break
    tick = int(line)
    frame = ""
    if frames < 1800 and (tick == 0 or want(tick)):
        print("frame", flush=True)
        raw = sys.stdin.buffer.read(960 * 540 * 3)
        if len(raw) != 960 * 540 * 3:
            break
        # Shift 0..255 to 1..256 without passing a NUL to the QuickJS C binding.
        frame = raw.translate(table).decode("latin1").replace("\x00", "\u0100")
        frames += 1
    result = step(tick, frame)
    if not isinstance(result, str) or len(result) > 256:
        break
    print(result, flush=True)
