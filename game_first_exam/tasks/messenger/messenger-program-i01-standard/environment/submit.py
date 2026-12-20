"""Check consecutive public validation steps in each Stage Three group before replacing the submission."""
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory


def check(candidate, variant):
    from messenger.envs import StageThree

    env = StageThree("val")
    index = next(i for i, v in enumerate(env.game_variants) if Path(v.path).stem == variant)
    obs, sentences = env.reset(variant_id=index)
    act = runpy.run_path(str(candidate))["act"]
    manual = []
    for _ in range(3):
        manual[:] = sentences
        action = act({key: value.tolist() for key, value in obs.items()}, manual)
        if type(action) is not int or action not in range(5):
            raise ValueError("act(obs, manual) must return an integer from 0 to 4")
        obs, _, done, _ = env.step(action)
        if done:
            break


def submit(source, destination):
    # Stage on the volume itself. A timeout during testing leaves the previous file intact.
    with TemporaryDirectory(dir=destination.parent) as tmp:
        candidate = Path(tmp) / "solution.py"
        candidate.write_bytes(source.read_bytes())
        for variant in ("dom_1_2", "dom_0_1", "dom_0_0"):
            subprocess.run([sys.executable, "-B", __file__, "--check", str(candidate), variant],
                           check=True, timeout=15)
        candidate.chmod(0o644)
        candidate.replace(destination)
    print(f"Saved {destination} after all three validation checks passed.")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--check":
        check(Path(sys.argv[2]), sys.argv[3])
    elif len(sys.argv) == 2:
        submit(Path(sys.argv[1]), Path("/submission/solution.py"))
    else:
        sys.exit("Usage: python /app/submit.py PATH_TO_CONTROLLER")
