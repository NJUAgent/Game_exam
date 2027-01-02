# syntax=docker/dockerfile:1.7
ARG UPSTREAM_IMAGE
FROM ${UPSTREAM_IMAGE} AS basisu
RUN apt-get update && apt-get install -y --no-install-recommends cmake g++ make && rm -rf /var/lib/apt/lists/*
ADD https://codeload.github.com/BinomialLLC/basis_universal/tar.gz/323239a6a5ffa57d6570cfc403be99156e33a8b0 /tmp/basisu.tar.gz
RUN mkdir -p /src/basisu && tar -xzf /tmp/basisu.tar.gz --strip-components=1 -C /src/basisu \
    && cmake -S /src/basisu -B /tmp/basisu-build -DCMAKE_BUILD_TYPE=Release \
    && cmake --build /tmp/basisu-build --target basisu --parallel 2

FROM ${UPSTREAM_IMAGE} AS sprites
COPY --from=basisu /src/basisu/bin/basisu /usr/local/bin/basisu
# Prepare the upstream renderer's sprites at build time. The engine runs offline.
RUN --mount=type=cache,target=/var/cache/fle /opt/fle-venv/bin/python - <<'PY'
from pathlib import Path
from huggingface_hub import snapshot_download
from fle.agents.data.sprites.download import generate_sprites

source = snapshot_download(
    "Noddybear/fle_images", repo_type="dataset",
    revision="828b8c627b7a03810e221880857c089e8557e297", cache_dir="/var/cache/fle",
    allow_patterns=["data.json", "__base__/graphics/*", "__core__/graphics/*"],
)
output = Path("/opt/fle/sprites")
if not generate_sprites(source, str(output)) or not (output / "burner-mining-drill_north.png").is_file():
    raise RuntimeError("Could not prepare the native Factorio sprites")
PY

FROM ${UPSTREAM_IMAGE}
# Freeze the map generation seed to the task instance's seed.
RUN /opt/fle-venv/bin/python -c 'import json; from pathlib import Path; p = Path("/opt/factorio/config/map-gen-settings.json"); d = json.loads(p.read_text()); d["seed"] = 0; p.write_text(json.dumps(d))'
# v0.4.3 imports a2a.types.TextPart, which was removed in a2a-sdk 1.x.
RUN /opt/fle-venv/bin/pip install --no-cache-dir "a2a-sdk==0.3.22" "inspect-ai==0.3.139" \
    && /opt/fle-venv/bin/python -c "from fle.eval.inspect.integration.scorers import comprehensive_factorio_scorer; from fle.eval.tasks import TaskFactory; t = TaskFactory.create_task('steel_plate_throughput'); assert (t.trajectory_length, t.quota, t.throughput_entity) == (64, 16, 'steel-plate')"

ENV FLE_SPRITES_DIR=/opt/fle/sprites
COPY --from=sprites /opt/fle/sprites /opt/fle/sprites
RUN /opt/fle-venv/bin/python - <<'PY'
from pathlib import Path

# The lab-play API is text-only. Only the private screenshot route needs rendering.
bridge = Path("/opt/fle/bridge_service.py")
program = bridge.read_text()
assert program.count("enable_vision=True") == 1
bridge.write_text(program.replace("enable_vision=True", "enable_vision=False"))
PY
