# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:lunarlander-files-0.4.1@sha256:c02cf1e91134a1e6f225ed0f278b5d733db5cfe0c72e9b6327a9aa2e6ddec4e3 /requirements.txt /srv/requirements.txt
ENV PYTHONHASHSEED=0 SDL_VIDEODRIVER=dummy OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1
RUN if [ $(uname -m) = aarch64 ]; then apt-get update && apt-get install -y --no-install-recommends build-essential swig && rm -rf /var/lib/apt/lists/*; fi
# SWIG generates Box2D.py after the wheel has collected its Python modules.
RUN if [ "$(uname -m)" = aarch64 ]; then \
        mkdir /tmp/box2d-build && \
        TMPDIR=/tmp/box2d-build pip install --index-url https://pypi.tuna.tsinghua.edu.cn/simple --timeout 90 --no-clean --no-cache-dir -r /srv/requirements.txt && \
        cp /tmp/box2d-build/pip-install-*/box2d_*/library/Box2D/Box2D.py "$(python -c 'import sysconfig; print(sysconfig.get_path("platlib"))')/Box2D/" && \
        rm -rf /tmp/box2d-build; \
    else pip install --index-url https://pypi.tuna.tsinghua.edu.cn/simple --timeout 90 --no-cache-dir -r /srv/requirements.txt; fi
RUN python -c "import Box2D"
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:lunarlander-files-0.4.1@sha256:c02cf1e91134a1e6f225ed0f278b5d733db5cfe0c72e9b6327a9aa2e6ddec4e3 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:lunarlander-files-0.4.1@sha256:c02cf1e91134a1e6f225ed0f278b5d733db5cfe0c72e9b6327a9aa2e6ddec4e3 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
