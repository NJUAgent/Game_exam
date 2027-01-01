"""Build the practice SDK for the agent and offline controller images."""
import json
from pathlib import Path
import shutil


def export(source, target):
    for path in source.rglob("*.py"):
        dest = target / path.relative_to(source)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)

    envs = source / "envs"
    public = target / "envs"
    games = json.loads((envs / "games.json").read_text())
    splits = ("train_multi_comb", "train_single_comb", "val")
    (public / "games.json").write_text(json.dumps({key: games[key] for key in splits}))
    (public / "texts").mkdir()
    for name in ("text_train.json", "text_val.json"):
        shutil.copyfile(envs / "texts" / name, public / "texts" / name)
    for stage in ("stage_2", "stage_3"):
        shutil.copytree(envs / "vgdl_files" / stage, public / "vgdl_files" / stage)


if __name__ == "__main__":
    export(Path("/sdk/messenger"), Path("/public/messenger"))
