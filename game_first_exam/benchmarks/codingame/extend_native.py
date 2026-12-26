"""Extend a verified CodinGame bundle using separately supplied original checkouts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from prepare_native import HERE, command

EXAMS = ("blockout", "minesweeper", "potions", "ocean", "kitchen", "meanmax")
COMPAT_SHA256 = "b836e8af6fa00188bf75f2f612b60994bc40b0b37c682f745b9260721b30d0f7"


def rewrite(path, before, after):
    source = path.read_text()
    if source.count(before) != 1:
        raise ValueError(f"Unexpected upstream text in {path}")
    path.write_text(source.replace(before, after))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def manifest(package):
    return {str(path.relative_to(package)): digest(path)
            for path in sorted(package.rglob("*"))
            if path.is_file() and not path.is_symlink() and path.name != "sha256.json"}


def build_legacy(source, companion, target, javac):
    transport = companion / "src/Referee.java"
    if digest(transport) != COMPAT_SHA256:
        raise ValueError("Unexpected Mean Max compatibility source")
    marker = "abstract class MultiReferee extends AbstractReferee"
    core = transport.read_text()
    core = core[core.index(marker):]
    combined = target.parent / "Referee.java"
    combined.write_text((source / "Referee.java").read_text() + "\n" + core)
    rewrite(combined, "handleInitInputForReferee(3, new String[0]);",
            'handleInitInputForReferee(3, new String[]{"seed=" + Long.getLong("gameexam.seed", 0L)});')
    rewrite(combined, '                out.println("###Input " + nextPlayer);',
            '''                if (newRound) {
                    String[] view = getFrameDataForView(round, frame, true);
                    out.println("###View " + view.length);
                    for (String line : view) out.println(line);
                }
                out.println("###Input " + nextPlayer);''')
    rewrite(combined, '                        outputs[i] = s.nextLine();',
            '''                        outputs[i] = s.nextLine();
                        if (i == 0 && outputs[i].equals("###GameExamTimeout")) {
                            setPlayerTimeout(0, round, nextPlayer);
                            throw new LostException("timeout");
                        }''')
    # Preserve native numeric scores alongside the compatibility runner's ranks.
    rewrite(combined, '            updateScores();\n            if (players[0].score',
            '''            updateScores();
            out.printf("###Scores %d %d %d%n", players[0].score, players[1].score, players[2].score);
            if (players[0].score''')
    command(str(javac), "-d", str(target / "classes"), str(combined))
    combined.unlink()


def build(name, source, item, target, args):
    if (source / ".git").exists():
        revision = command("git", "-C", str(source), "rev-parse", "HEAD",
                           capture_output=True, text=True).stdout.strip()
    else:
        revision = (source / ".upstream-revision").read_text().strip()
    if revision != item["revision"]:
        raise ValueError(f"{name}: expected {item['revision']}, got {revision}")

    target.mkdir()
    (target / "deps").mkdir()
    javac = args.java_home / "bin/javac"
    if name == "meanmax":
        build_legacy(source, args.sources / "meanmax-compat", target, javac)
        return
    with tempfile.TemporaryDirectory(prefix=name + "-", dir=args.output.parent) as tmp:
        checkout = Path(tmp) / "source"
        shutil.copytree(source, checkout, ignore=shutil.ignore_patterns(".git", "target", "._*", ".DS_Store"))
        if name == "minesweeper":
            board = checkout / "src/main/java/minesweeper/Board.java"
            rewrite(board, "private void hideMines(Cell guess) {",
                    'private void hideMines(Cell guess) {\n'
                    '        Random random = new Random(Long.getLong("gameexam.minesweeper.seed", 0L));')
            rewrite(board, "            Random random = new Random();\n", "")
        if name == "potions":
            rewrite(checkout / "src/main/java/com/codingame/game/Game.java",
                    '''return Stream.of(
            deliveries.stream(),''',
                    '''return Stream.<Stream<? extends Spell>>of(
            deliveries.stream(),''')
            rewrite(checkout / "src/main/java/com/codingame/game/Game.java",
                    ".flatMap(Function.identity())", ".<Spell>flatMap(stream -> stream)")
        classpath_file = Path(tmp) / "classpath"
        env = {**os.environ, "JAVA_HOME": str(args.java_home)}
        command(str(args.maven), *args.maven_option, "-B", "-q", "-Dmaven.test.skip=true",
                "compile", "dependency:build-classpath", "-Dmdep.includeScope=runtime",
                f"-Dmdep.outputFile={classpath_file}", cwd=checkout, env=env)
        cp = classpath_file.read_text().strip()
        shutil.copytree(checkout / "target/classes", target / "classes")
        for jar in cp.split(os.pathsep):
            shutil.copy2(jar, target / "deps")
        command(str(javac), "-cp", cp, "-d", str(target / "classes"), str(HERE / "Match.java"))
        if item["seats"] == 1:
            (target / "case").mkdir()
            shutil.copy2(checkout / "config/test1.json", target / "case/test1.json")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "sources", "output", "maven", "java-home"):
        p.add_argument(f"--{name}", required=True, type=lambda s: Path(s).resolve())
    p.add_argument("--maven-option", action="append", default=[])
    p.add_argument("--exam", action="append", choices=EXAMS)
    args = p.parse_args()
    names = args.exam or EXAMS
    exams = json.loads((HERE / "exams.json").read_text())
    if json.loads((args.base / "sha256.json").read_text()) != manifest(args.base):
        p.error("Unexpected base native bundle contents")
    if args.output.exists():
        p.error("Use a fresh output directory")
    with tempfile.TemporaryDirectory(dir=args.output.parent, prefix=".native-coverage-") as tmp:
        work = Path(tmp) / "bundle"
        shutil.copytree(args.base, work, symlinks=True)
        for name in names:
            build(name, args.sources / name, exams[name], work / name, args)
        (work / "sha256.json").write_text(json.dumps(manifest(work), indent=2) + "\n")
        work.rename(args.output)


if __name__ == "__main__":
    main()
