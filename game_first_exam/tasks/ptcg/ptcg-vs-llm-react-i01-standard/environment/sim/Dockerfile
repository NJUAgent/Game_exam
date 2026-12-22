FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 MPLBACKEND=Agg
COPY --from=ghcr.io/mll-lab-nu/efe:ptcg-files-0.1.1@sha256:80f6e03cde86702a8dc0fccbf7467918f89bf9e23b56502f3a94a2fb0a380b7b /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:ptcg-files-0.1.1@sha256:80f6e03cde86702a8dc0fccbf7467918f89bf9e23b56502f3a94a2fb0a380b7b /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:ptcg-files-0.1.1@sha256:80f6e03cde86702a8dc0fccbf7467918f89bf9e23b56502f3a94a2fb0a380b7b /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:ptcg-files-0.1.1@sha256:80f6e03cde86702a8dc0fccbf7467918f89bf9e23b56502f3a94a2fb0a380b7b /replay_renderer.py /srv/replay_renderer.py
COPY --from=ghcr.io/mll-lab-nu/efe:ptcg-files-0.1.1@sha256:80f6e03cde86702a8dc0fccbf7467918f89bf9e23b56502f3a94a2fb0a380b7b /react_agent.py /srv/react_agent.py
COPY --from=ghcr.io/mll-lab-nu/efe:ptcg-files-0.1.1@sha256:80f6e03cde86702a8dc0fccbf7467918f89bf9e23b56502f3a94a2fb0a380b7b /card_images.json /srv/card_images.json
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
