"""Small GLES host for the upstream WebGL calls used by Push Back."""
import base64
import ctypes as c
import json
import os
from pathlib import Path
import re
import sys
import quickjs

# Set these before loading EGL, including for standalone adapter runs. The
# llvmpipe defaults depend on the host CPU. Wider x86 paths shift particles
# enough to change eight frozen openings after just four frames.
os.environ.update(
    EGL_PLATFORM="surfaceless",
    LIBGL_ALWAYS_SOFTWARE="true",
    GALLIUM_DRIVER="llvmpipe",
    GALLIUM_OVERRIDE_CPU_CAPS="sse2",
    LP_NATIVE_VECTOR_WIDTH="128",
    LP_NUM_THREADS="1",
)

P = c.c_void_p
I = c.c_int
egl = c.CDLL("libEGL.so.1")
gl = c.CDLL("libGLESv2.so.2")
for name in ("eglGetDisplay", "eglCreateContext", "eglCreatePbufferSurface"):
    getattr(egl, name).restype = P
display = P(egl.eglGetDisplay(None))
assert egl.eglInitialize(display, None, None)
config, count = P(), I()
attrs = (I*5)(0x3033, 1, 0x3040, 4, 0x3038)
assert egl.eglChooseConfig(display, attrs, c.byref(config), 1, c.byref(count)) and count.value
surface = P(egl.eglCreatePbufferSurface(display, config, (I*5)(0x3057, 256, 0x3056, 256, 0x3038)))
context = P(egl.eglCreateContext(display, config, None, (I*3)(0x3098, 3, 0x3038)))
assert egl.eglMakeCurrent(display, surface, surface, context)


def invoke(name, raw):
    args = json.loads(raw)
    if name == "getExtension":
        return True
    if name in ("createTexture", "createFramebuffer", "createBuffer"):
        obj = I()
        getattr(gl, "glGen"+name[6:]+"s")(1, c.byref(obj))
        return obj.value
    if name == "shaderSource":
        return gl.glShaderSource(args[0], 1, c.byref(c.c_char_p(args[1].encode())), None) and None
    if name == "getShaderParameter":
        out = I()
        gl.glGetShaderiv(*args, c.byref(out))
        return out.value
    if name == "getShaderInfoLog":
        log = c.create_string_buffer(4096)
        gl.glGetShaderInfoLog(args[0], len(log), None, log)
        return log.value.decode()
    if name in ("getAttribLocation", "getUniformLocation"):
        args[1] = args[1].encode()
    if name == "uniformMatrix4fv":
        args = [args[0], 1, 0, (c.c_float*16)(*args[2])]
    if name == "bufferData":
        args = [args[0], 12, (c.c_float*3)(*args[1]), args[2]]
    if name == "texImage2D" and args[7] == 5126:
        args[2] = 0x8814
    if name == "vertexAttribPointer":
        args[-1] = None
    if name == "readPixels":
        buf = (c.c_ubyte*(args[2]*args[3]*4))()
        gl.glReadPixels(*args, buf)
        global objects
        objects = {}
        active = []
        for off in range(0, len(buf), 4):
            if buf[off+1] > max(buf[off], buf[off+2]):
                active.append(off)
            elif buf[off] or buf[off+2]:
                r, g, b = buf[off], buf[off+1], buf[off+2]
                color = ("yellow" if r == g > b else "purple" if r == b > g else
                         "red" if r > max(g, b) else "blue" if b > max(r, g) else None)
                if color:
                    objects.setdefault(color, []).append([(off >> 2) % 256, off >> 10])
        return json.dumps(active)
    result = getattr(gl, "gl"+name[0].upper()+name[1:])(*args)
    if name.startswith(("get", "create")):
        return result


def launch(path, level):
    js = quickjs.Context()
    js.add_callable("invoke", invoke)
    js.eval(Path(__file__).with_name("host.js").read_text())
    source = re.split(r"<script[^>]*>", Path(path).read_text())[-1].split("</script>")[0]
    js.eval(source.replace("g.loadLevel=", "globalThis.sim=g;g.loadLevel="))
    js.eval(f"sim.loadLevel({level})")
    return js


def read_surface(size):
    buf = (c.c_ubyte*(size*size*4))()
    gl.glReadPixels(0, 0, size, size, 6408, 5121, buf)
    return bytes(buf)


def emit(game, command, initial=False):
    packet = json.loads(game.eval("advance(..."+json.dumps(command)+")"))
    binding = I()
    gl.glGetIntegerv(0x8CA6, c.byref(binding))
    if initial:
        game.eval("sim.gl.bindFramebuffer(sim.gl.FRAMEBUFFER,sim.fb1[0])")
        field = read_surface(512)
        packet["terrain"] = [
            "".join("#" if field[4*(512*y+x)] >= 96 else "." for x in range(4, 512, 8))
            for y in range(4, 512, 8)
        ]
    gl.glBindFramebuffer(0x8D40, 0)
    packet["frame"] = base64.b64encode(read_surface(256)).decode("ascii")
    gl.glBindFramebuffer(0x8D40, binding.value)
    packet["objects"] = objects
    print(json.dumps(packet), flush=True)


if __name__ == "__main__":
    game = launch(sys.argv[1], int(sys.argv[2]))
    emit(game, [0, 0, 0, 0, 4], initial=True)
    for line in sys.stdin:
        emit(game, json.loads(line))
