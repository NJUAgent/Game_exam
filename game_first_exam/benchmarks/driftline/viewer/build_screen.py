"""Build the offline browser payload from the pinned upstream checkout, outside the worktree."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
COMMIT = "efeedc54cfc58c968c4d9ada6fef8aacdbcb690f"


def pack(work, target):
    # Use the original HTML entry and Vite module graph, including import.meta.glob assets.
    (work / "src/main.ts").write_bytes((HERE / "native.ts").read_bytes())
    html = work / "index.html"
    html.write_text(
        "".join(
            line
            for line in html.read_text().splitlines(True)
            if 'rel="icon"' not in line
        )
    )
    subprocess.run(
        ["node", "node_modules/vite/bin/vite.js", "build", "--target", "esnext"],
        cwd=work,
        env=dict(os.environ, VITE_COMMIT_SHA=COMMIT),
        check=True,
    )
    dist = work / "dist"
    with ZipFile(target, "w") as archive:
        for source in sorted(dist.rglob("*")):
            if source.is_file():
                archive.writestr(
                    ZipInfo(source.relative_to(dist).as_posix()),
                    source.read_bytes(),
                    compress_type=ZIP_DEFLATED,
                )
        for source in [
            work / "assets/LICENSE",
            *sorted((work / "assets/LICENSES").glob("*.txt")),
            work / "node_modules/three/LICENSE",
        ]:
            archive.writestr(
                ZipInfo(source.relative_to(work).as_posix()), source.read_bytes()
            )


def main(upstream):
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        source = subprocess.check_output(
            [
                "git",
                "-C",
                upstream,
                "archive",
                COMMIT,
                "src",
                "assets",
                "package.json",
                "package-lock.json",
                "index.html",
            ]
        )
        subprocess.run(["tar", "-x"], cwd=work, input=source, check=True)
        subprocess.run(["npm", "ci", "--no-audit", "--no-fund"], cwd=work, check=True)
        pack(work, HERE.parent / "screen.zip")


if __name__ == "__main__":
    main(sys.argv[1])
