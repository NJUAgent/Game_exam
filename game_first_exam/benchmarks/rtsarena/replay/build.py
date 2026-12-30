"""Developer-only rebuild: python replay/build.py /path/to/rts-arena /path/to/esbuild."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
UPSTREAM = "2f496923664e2127f398747c60b80b804a30889a"


def between(text, start, end):
    return text[text.index(start) : text.index(end, text.index(start))]


def build(root, esbuild):
    def source(name):
        return subprocess.check_output(
            ["git", "-C", root, "show", f"{UPSTREAM}:{name}"]
        ).decode()

    assert subprocess.check_output([esbuild, "--version"]).strip() == b"0.28.2"
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        for folder in ("sim", "render"):
            files = (
                subprocess.check_output(
                    [
                        "git",
                        "-C",
                        root,
                        "ls-tree",
                        "-r",
                        "--name-only",
                        UPSTREAM,
                        folder,
                    ]
                )
                .decode()
                .splitlines()
            )
            for name in files:
                if name.endswith((".mjs", ".js")):
                    f = base / name
                    f.parent.mkdir(exist_ok=True, parents=True)
                    f.write_text(source(name))
                    if (
                        folder == "sim"
                        and f.read_bytes()
                        != (HERE.parent / "native" / name).read_bytes()
                    ):
                        raise ValueError(f"simulator mismatch in {name}")

        # Preserve the native scene, HUD, physics and camera. Replace the
        # spectator transport, live controls and lobby with offline playback.
        # The two upstream overview branches expect different inputs.
        # A spectator supplies w/d, while broadcast supplies dist.
        rig = base / "render/cinema.mjs"
        text = rig.read_text()
        assert text.count("case 'overview':") == 2
        rig.write_text(text.replace("case 'overview':", "case 'broadcastOverview':", 1))
        spec = source("server/spectate.mjs")
        app = source("render/app.mjs")
        app = app.replace(
            between(app, "const god = BC", "let godWorld"), "const god = null;\n"
        )
        app = app.replace("BC ? null : new AudioEngine()", "null")
        app = app.replace(
            "Math.floor(now / 7) % 4", "(1 + Math.floor((now - openingTime) / 7)) % 4"
        )
        app = app.replace("fetch(", "control(")
        hud = base / "render/hud.mjs"
        hud.write_text(
            hud.read_text().replace(
                "this.findNext();",
                """
    const again = document.createElement("button");
    again.textContent = "Watch again";
    again.onclick = () => location.reload();
    b.append(again);
    if (o.reason === "resign" && !w) b.querySelector("h1").textContent = "Resignation";
    if (o.reason === "technical" && !w) b.querySelector("h1").textContent = "Double fault";
    if (o.reason === "cutoff" && !w) b.querySelector("h1").textContent = "Time limit";
    """,
            )
        )
        init = between(
            app[app.index("function connect() {") :],
            "if (!G) { buildWorld(m)",
            "} else if (m.type === 'snap'",
        ).rstrip()
        transport = (HERE / "offline.mjs").read_text()
        transport = transport.replace("/* INIT */", init)
        transport = transport.replace(
            "/* SNAPSHOTS */",
            between(spec, "  fellsNow() {", "// ---------------- http / sse"),
        )
        transport = transport.replace(
            "Buffer.from(f).toString('base64')", "btoa(String.fromCharCode(...f))"
        )
        app = app.replace(
            between(app, "function connect() {", "window.__rts ="), transport + "\n"
        )
        (base / "render/app.mjs").write_text(app)
        js = subprocess.check_output(
            [
                esbuild,
                str(base / "render/app.mjs"),
                "--bundle",
                "--format=esm",
                "--minify",
                "--target=es2022",
                "--external:node:*",
                "--define:location.search=" + json.dumps("?models=classic"),
            ]
        ).decode()
        # Normalize whitespace in upstream multiline GLSL strings.
        js = "\n".join(line.expandtabs(2).rstrip() for line in js.split("\n"))
        if "</script" in js.lower():
            raise ValueError("unexpected module terminator")
        html = source("render/index.html")
        html = html.replace(
            '<link rel="stylesheet" href="style.css">',
            "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:\">"
            + "<style>"
            + source("render/style.css")
            + (HERE / "offline.css").read_text()
            + "</style>",
        )
        html = html.replace("G: God mode", "R: restart").replace("F: fog", "F: P1 fog")
        html = html.replace(
            '<button data-x="8">8x</button>',
            '<button data-x="8">8x</button><button data-x="32">32x</button><button data-x="restart">↺</button>',
        )
        licenses = source("LICENSE") + "\n" + source("render/vendor/three.LICENSE")
        html = html.replace(
            '<script type="module" src="app.mjs"></script>',
            '<script id="match" type="application/json">__MATCH_DATA__</script>\n<script type="module">\n/*\n'
            + licenses
            + "*/\n"
            + js
            + "</script>",
        )
        (HERE.parent / "viewer.html").write_text(html)


if __name__ == "__main__":
    build(*sys.argv[1:])
