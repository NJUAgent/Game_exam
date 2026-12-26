FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
# Playwright's bundled Node needs libatomic before it can install Chromium.
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir Pillow==11.3.0 quickjs==1.19.4 numpy==1.26.4 playwright==1.66.0
RUN python -m playwright install --with-deps --only-shell chromium && apt-get update && apt-get install -y --no-install-recommends fonts-noto-cjk libvulkan1 libegl1 libglx0 libx11-xcb1 libxcb-dri3-0 libxcb-present0 libxcb-randr0 libxcb-sync1 libxcb-xfixes0 libxshmfence1 libxrandr2 libwayland-client0 libwayland-server0 libgbm1 && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /etc/vulkan/icd.d /usr/share/glvnd/egl_vendor.d \
    && echo '{"file_format_version":"1.0.0","ICD":{"library_path":"libGLX_nvidia.so.0","api_version":"1.3.0"}}' > /etc/vulkan/icd.d/nvidia_icd.json \
    && echo '{"file_format_version":"1.0.0","ICD":{"library_path":"libEGL_nvidia.so.0"}}' > /usr/share/glvnd/egl_vendor.d/10_nvidia.json
WORKDIR /srv
RUN python - <<'PYTHON'
import hashlib
from pathlib import Path
from urllib.request import Request, urlopen

request = Request("https://claude-opus-5-5-qqfeiche3d.pages.dev/",
                  headers={"User-Agent": "QQSpeed-Benchmark/1.3.1"})
with urlopen(request, timeout=90) as response:
    page = response.read()
if hashlib.sha256(page).hexdigest() != "8765c7eee4cd33e00fa4265d22b1e961852189dffdf27ecb42f76148a3934eff":
    raise SystemExit("Unexpected QQSpeed runtime digest")
Path("/srv/upstream.html").write_bytes(page)
PYTHON
ENV QQSPEED_HTML=/srv/upstream.html NVIDIA_DRIVER_CAPABILITIES=graphics,compute,utility VK_ICD_FILENAMES=/etc/vulkan/icd.d/nvidia_icd.json __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/10_nvidia.json
RUN pip install --no-cache-dir PyYAML==6.0.3
WORKDIR /repo
