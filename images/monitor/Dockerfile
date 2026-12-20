# monitor: the resource monitor sidecar (service `rcb_monitor` in every task; docs/protocol/README.md §6) and
# the verifier step's code. The runtime is Python only (BASE: python:3.12-slim-bookworm with PYTHONUNBUFFERED=1,
# PYTHONDONTWRITEBYTECODE=1, NVIDIA_DRIVER_CAPABILITIES=utility, so the NVIDIA runtime / CDI inject libnvidia-ml when the
# task reserves a GPU; WORKDIR /var/rcb-monitor). On top: the monitor's code at /opt/rcb_monitor/, from its one source,
# images/monitor/rcb_monitor/ (staged as the build context, images/monitor/BUILD_CONTEXT). A task mounts only its limits.json there, and its
# verifier image takes rcb_limits.py from this image (`COPY --from`). Public. Tag = images/monitor/VERSION; tasks pin the
# digest and images/monitor/rcb_monitor/inject.py CONTENTS the files' sha256 (`inject.py verify-image` checks an image).
# Reproduce this digest locally with python images/monitor/rcb_monitor/inject.py build-local.
# The previous release supplies the pinned Python runtime. Replace the three scripts together.
ARG BASE=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a
FROM ${BASE}
COPY monitor.py rcb_limits.py selftest.py /opt/rcb_monitor/
