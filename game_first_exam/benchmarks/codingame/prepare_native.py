"""Stage the pinned native game dependencies from prepared research checkouts."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
PILOTS = {"ants": ("ants", "ants.cp"), "selenia": ("selenia", "selenia.cp"),
          "seabed": ("srcproj", "classpath"), "olymbits": ("olymbits", "olymbits.cp")}


PILOTS.update({exam: (exam, exam + ".cp") for exam in ("snakebyte", "locm", "bender", "knights", "poker")})


def command(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def prepare(pilot, dest, trees, typescript):
    manifest = json.loads((HERE / "exams.json").read_text())
    dest.mkdir()
    java = pilot / "jdk17/bin"
    command(str(java / "jlink"), "--add-modules", "java.se,java.naming,jdk.unsupported,jdk.management,jdk.crypto.ec",
            "--strip-debug", "--no-man-pages", "--no-header-files", "--compress=2", "--output", str(dest / "java"))
    for exam, (project, cp) in PILOTS.items():
        item = manifest[exam]
        worktree = trees / item["repo"].replace("/", "_")
        if not worktree.exists() and exam == "seabed":
            worktree = pilot.parent / "seabed"
        actual = command("git", "-C", str(worktree), "rev-parse", "HEAD", capture_output=True, text=True).stdout.strip()
        if actual != item["revision"]:
            raise ValueError(f"Unexpected {exam} revision: {actual}")
        source = pilot / project
        classpath = (pilot / cp).read_text().strip()
        target = dest / exam
        shutil.copytree(source / "target/classes", target / "classes")
        resources = source / "src/main/resources"
        if (resources / "view/ts").is_dir():
            input_ts = resources / "view/ts"
            output_js = target / "classes/view/graphics"
        else:
            input_ts = resources / "ts"
            output_js = target / "classes/view"
        if input_ts.is_dir():
            command("node", str(HERE / "compile_view.cjs"), str(typescript), str(input_ts), str(output_js))
        (target / "deps").mkdir()
        for jar in classpath.split(":"):
            shutil.copy2(jar, target / "deps")
        command(str(java / "javac"), "-cp", classpath, "-d", str(target / "classes"), str(HERE / "Match.java"))
        if exam in ("snakebyte", "locm", "ants", "seabed", "olymbits"):
            boss = target / "boss"
            boss.mkdir()
            if exam == "locm":
                command(str(java / "javac"), "-d", str(boss), str(source / "config/Boss.java"))
            else:
                shutil.copy2(source / "config/Boss.py", boss)
        if item["seats"] == 1:
            (target / "case").mkdir()
            shutil.copy2(source / "config/test1.json", target / "case")
    files = {}
    for path in sorted(dest.rglob("*")):
        if path.is_file() and not path.is_symlink():
            with path.open("rb") as file:
                files[str(path.relative_to(dest))] = hashlib.file_digest(file, "sha256").hexdigest()
    (dest / "sha256.json").write_text(json.dumps(files, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pilot", type=lambda path: Path(path).resolve())
    parser.add_argument("dest", type=lambda path: Path(path).resolve())
    parser.add_argument("--typescript", type=lambda path: Path(path).resolve(), required=True)
    args = parser.parse_args()
    prepare(args.pilot, args.dest, args.pilot.parent / "trees", args.typescript)
