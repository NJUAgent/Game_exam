"""Build the offline linux/amd64 worker. Optional archive cache for offline builds."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request

REV = "bd2ba292f3b73721b0b09b0aab7e2671742bd90c"
ARCHIVES = {
    "upstream": (f"https://codeload.github.com/DunnWithAI/hallucinating-splines/tar.gz/{REV}",
                 "fdfb29ceae85f1648be13863b2d1e941f3a021d373b8fbe2cebe848421228a98"),
    "node": ("https://registry.npmjs.org/node-linux-x64/-/node-linux-x64-22.16.0.tgz",
             "116c7f8614cbe122ef609aedf1496b3f29290a124413f738aa8fa7b869d5967d"),
    "esbuild": ("https://registry.npmjs.org/@esbuild/linux-x64/-/linux-x64-0.25.12.tgz",
                "f7efc127658a108dcda9d4210b01804ee8f5d6b3acbd6d63f20aa51d3b50bd5f"),
}


def build(home, cache):
    home.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, (url, digest) in ARCHIVES.items():
            archive = (cache or Path(tmp)) / (name + ".tgz")
            if not archive.exists():
                with urllib.request.urlopen(url, timeout=120) as response, archive.open("wb") as out:
                    shutil.copyfileobj(response, out)
            with archive.open("rb") as f:
                if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                    raise ValueError(f"archive digest mismatch: {name}")
            with tarfile.open(archive) as tar:
                tar.extractall(Path(tmp) / name, filter="data")
        src = home / "source"
        shutil.copytree(Path(tmp) / "upstream" / ("hallucinating-splines-" + REV), src, dirs_exist_ok=True)
        node = Path(tmp) / "node/package"
        shutil.copy(node / "bin/node", home / "node")
        shutil.copy(node / "LICENSE", home / "NODE-LICENSE")
        shutil.copy(Path(__file__).with_name("bridge.ts"), src)
        (src / "offline.ts").write_text("export class DurableObject {}\n")
        subprocess.run([Path(tmp) / "esbuild/package/bin/esbuild", "bridge.ts", "--bundle",
                        "--alias:cloudflare:workers=./offline.ts", "--platform=node", "--target=node22",
                        "--outfile=../bridge.cjs"], cwd=src, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("home", type=Path)
    parser.add_argument("--cache", type=Path)
    args = parser.parse_args()
    build(args.home, args.cache)
