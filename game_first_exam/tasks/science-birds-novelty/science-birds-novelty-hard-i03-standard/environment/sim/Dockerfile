FROM game-exam-science-birds-novelty:1bc38e50-rgb-ws
USER root
ENTRYPOINT []
ENV PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
RUN command -v xvfb-run && command -v xauth
RUN python -m pip install --no-cache-dir --no-deps imageio==2.37.0 imageio-ffmpeg==0.6.0
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:science-birds-novelty-files-0.2.7@sha256:3319cc5341ceea6bb1c77a1d3c26eccb648aa7251af9bb1a16da9e29b24d80ca /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:science-birds-novelty-files-0.2.7@sha256:3319cc5341ceea6bb1c77a1d3c26eccb648aa7251af9bb1a16da9e29b24d80ca /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
RUN mkdir -p /data && chown sciencebirds /data
USER sciencebirds
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:live-replay-files-1.0.0@sha256:672ac616eae7623894f797a6de10b68cc86009584e791512cd5de390c5a67a08 /capture.py /serve.py /srv/
CMD ["python3", "/srv/serve.py"]
