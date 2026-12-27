FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS engine-builder
WORKDIR /srv
RUN apt-get update && apt-get install -y --no-install-recommends g++ liblua5.4-dev libsqlite3-dev libgoogle-glog-dev && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:ygoenv-files-0.2.0@sha256:dc5781925156d236e48b27d16af510b90cc41f903b754dab0fb42303cc06ca2e /install_engine.py /srv/install_engine.py
COPY --from=ghcr.io/mll-lab-nu/efe:ygoenv-files-0.2.0@sha256:dc5781925156d236e48b27d16af510b90cc41f903b754dab0fb42303cc06ca2e /build_engine.py /srv/build_engine.py
RUN python3 /srv/build_engine.py

FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
WORKDIR /srv
RUN apt-get update && apt-get install -y --no-install-recommends libstdc++6 fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:ygoenv-files-0.2.0@sha256:dc5781925156d236e48b27d16af510b90cc41f903b754dab0fb42303cc06ca2e /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --no-deps --retries 5 --timeout 120 -r /srv/requirements.txt
RUN pip install --no-cache-dir --no-deps chex==0.1.86 toolz==1.0.0 distrax==0.1.5 tensorflow-probability==0.24.0 decorator==5.1.1 gast==0.6.0 six==1.17.0
RUN apt-get update && apt-get install -y --no-install-recommends liblua5.4-0 libgoogle-glog0v6 && rm -rf /var/lib/apt/lists/*
ENV PYTHONPATH=/srv/ygo-agent/ygoenv:/srv/ygo-agent
COPY --from=engine-builder /srv/ygo-agent /srv/ygo-agent
COPY --from=engine-builder /srv/script /srv/script
COPY --from=engine-builder /srv/ygo_commit.txt /srv/ygo_commit.txt
RUN python3 -c "import ygoenv.ygopro, ygoai.rl.jax.agent, imageio, imageio_ffmpeg"
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:ygoenv-files-0.2.0@sha256:dc5781925156d236e48b27d16af510b90cc41f903b754dab0fb42303cc06ca2e /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:ygoenv-files-0.2.0@sha256:dc5781925156d236e48b27d16af510b90cc41f903b754dab0fb42303cc06ca2e /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
ENV YGO_DIR=/srv/ygo-agent
ENV YGO_COMMIT_FILE=/srv/ygo_commit.txt
CMD ["python3", "/srv/server.py"]
