FROM docker.io/library/python:3.10.12-slim-bookworm@sha256:4d440b214e447deddc0a94de23a3d97d28dfafdf125a8b4bb8073381510c9ee2
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates libasound2 libgl1 libgl1-mesa-dri libglx-mesa0 libglib2.0-0 \
    libx11-6 libxcursor1 libxext6 libxfixes3 libxi6 libxinerama1 libxrandr2 \
    libxrender1 libvulkan1 mesa-vulkan-drivers xauth xvfb \
    && rm -rf /var/lib/apt/lists/*
ENV LIBGL_ALWAYS_SOFTWARE=1 HOME=/tmp
ENV PYTHONUNBUFFERED=1
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:towermind-files-0.3.0@sha256:05acaf3136da4dc21a5dd268b2960704969b5dc82b11c343d85874116c338d2d /requirements.txt /native_assets.py /SOURCE.json /srv/
RUN pip install --no-cache-dir --no-deps setuptools==84.2.1 wheel==0.45.1 \
    && pip install --no-cache-dir --no-deps --no-build-isolation -r requirements.txt \
    && pip check
RUN --mount=type=cache,id=towermind-assets-7ac5d5cb815c,sharing=locked,target=/var/cache/towermind \
    if [ -d /var/cache/towermind/verified ]; then \
        mkdir -p /opt/towermind \
        && cp /var/cache/towermind/verified/linux.zip /var/cache/towermind/verified/wrappers.py /opt/towermind/; \
    fi \
    && python native_assets.py /opt/towermind \
    && if [ ! -d /var/cache/towermind/verified ]; then \
        pending=$(mktemp -d /var/cache/towermind/.pending.XXXXXX) \
        && cp /opt/towermind/linux.zip /opt/towermind/wrappers.py "$pending/" \
        && mv "$pending" /var/cache/towermind/verified; \
    fi
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /reducers.py /config_schema.py /contracts.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:towermind-files-0.3.0@sha256:05acaf3136da4dc21a5dd268b2960704969b5dc82b11c343d85874116c338d2d /adapter.py /native.py /instance_schema.py /settlement.py /srv/
RUN mkdir -p /data && chown 65534:65534 /data
COPY instance.json /srv/instance.json
USER 65534:65534
COPY --from=ghcr.io/mll-lab-nu/efe:live-replay-files-1.0.1@sha256:0ad20131fd9eb975bba03458b410628b059f174ed0e236b5456837d98cfc0973 /capture.py /serve.py /srv/
CMD ["xvfb-run", "-a", "-s", "-screen 0 1400x900x24", "python", "/srv/serve.py"]
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/episode_evidence.py
