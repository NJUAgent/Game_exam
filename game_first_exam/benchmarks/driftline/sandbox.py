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
   return JSON.stringify(act({tick,width:240,height:136,rgb},paramsFromFile,actionsFromFile));
 };
})()""")
print("ready", flush=True)
ctx.set_time_limit(0.01)
table = {i: i + 1 for i in range(256)}
while True:
    line = sys.stdin.buffer.readline()
    if not line:
        break
    tick = int(line)
    # Avoid embedded NUL in the QuickJS C string.
    frame = (
        sys.stdin.buffer.read(240 * 136 * 3).decode("latin1").translate(table)
        if tick % 10 == 0
        else ""
    )
    result = step(tick, frame)
    if not isinstance(result, str) or len(result) > 256:
        break
    print(result, flush=True)
