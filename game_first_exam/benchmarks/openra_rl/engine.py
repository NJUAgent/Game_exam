"""Build the pinned OpenRA server with the exam's opt-in RNG seed."""
from pathlib import Path
import subprocess
from urllib.request import urlopen

import instance_schema as schema


def build_runtime():
    base = Path(__file__).resolve().parent
    upstream = schema.SOURCE_URL + "#" + schema.SOURCE_COMMIT
    tag = schema.RUNTIME_IMAGE
    url = f"https://raw.githubusercontent.com/yxc20089/OpenRA-RL/{schema.SOURCE_COMMIT}/Dockerfile"
    with urlopen(url, timeout=60) as response:
        source = response.read().decode()
    # The upstream Dockerfile normally tracks HEAD instead of its recorded gitlink.
    clone = 'RUN git clone --depth=1 "$OPENRA_REPO" /src/openra'
    build = "RUN make TARGETPLATFORM=unix-generic CONFIGURATION=Release"
    if source.count(clone) != 1 or source.count(build) != 1:
        raise ValueError("Unexpected upstream OpenRA build")
    source = source.replace(clone, (
        'RUN git init /src/openra && git -C /src/openra fetch --depth=1 "$OPENRA_REPO" '
        f'{schema.ENGINE_COMMIT} && git -C /src/openra checkout FETCH_HEAD'
    ))
    source = source.replace(build, (
        "COPY --from=exam /exam-seed.patch /tmp/exam-seed.patch\n"
        "RUN git apply --unidiff-zero /tmp/exam-seed.patch\n" + build
    ))
    subprocess.run(["docker", "build", "--build-context", f"exam={base}", "-f", "-",
                    "-t", tag + "-engine", upstream], input=source.encode(), check=True)
    subprocess.run(["docker", "build", "--build-arg", "ENGINE=" + tag + "-engine",
                    "-t", tag, "-f", base / "Dockerfile.runtime", base], check=True)


if __name__ == "__main__":
    build_runtime()
