FROM game-exam-fle:6439e18b7870770454cf91eb36b3d1e6412724f4
# Keep the native game and its private RCON endpoint on engine loopback only.
RUN python - <<'PY'
from pathlib import Path
path = Path("/etc/supervisor/conf.d/fle.conf")
text = path.read_text()
flags = "--port 34197 --rcon-port 27015"
assert text.count(flags) == 1
path.write_text(text.replace(flags, "--bind 127.0.0.1:34197 --rcon-bind 127.0.0.1:27015"))
PY
COPY --from=ghcr.io/mll-lab-nu/efe:factorio-files-0.8.0@sha256:63887d2a4c91ab044ada2ca8f46311490e20a3f7af46b4fade607bfcecb0c2e4 /window_probe.py /factory_test.lua /opt/fle/
RUN /opt/fle-venv/bin/python /opt/fle/window_probe.py
