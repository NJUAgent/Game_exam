"""QuickJS subprocess, no Python or OS bindings."""

import codecs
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
# The parent sends no entrant bytes until trusted initialization succeeds.
print("runtime-ready", flush=True)
bundle = json.loads(sys.stdin.buffer.readline())
ctx.eval(bundle["driver.js"])
ctx.eval("const paramsFromFile=" + json.dumps(bundle.get("params.json", {})) + ";")
ctx.eval("const actionsFromFile=" + json.dumps(bundle.get("actions.json", [])) + ";")
step = ctx.eval("""(()=>{
 let rgb = "";
 return (tick,next) => {
   rgb = next;
   return JSON.stringify(act({tick,width:480,height:270,rgb},paramsFromFile,actionsFromFile));
 };
})()""")
print("ready", flush=True)
ctx.set_time_limit(0.01)
# Preserve rgb.charCodeAt(i) - 1 for all bytes without a per-byte Python lookup.
table = "".join(map(chr, range(1, 257)))
while True:
    line = sys.stdin.buffer.readline()
    if not line:
        break
    if line == b"image\n":
        data = sys.stdin.buffer.read(480 * 270 * 3)
        if len(data) != 480 * 270 * 3:
            break
        frame = codecs.charmap_decode(data, "strict", table)[0]
    else:
        tick = int(line)
        frame = ""
    result = step(tick, frame)
    if not isinstance(result, str) or len(result) > 4096:
        break
    print(result, flush=True)
