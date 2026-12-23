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
COPY --from=ghcr.io/mll-lab-nu/efe:science-birds-novelty-files-0.2.8@sha256:4baad1cc5d347ccfe622ec15db83dc3cd8da3f9243b394a22f163b0cd621eeda /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:science-birds-novelty-files-0.2.8@sha256:4baad1cc5d347ccfe622ec15db83dc3cd8da3f9243b394a22f163b0cd621eeda /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
RUN mkdir -p /data && chown sciencebirds /data
USER sciencebirds
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:live-replay-files-1.0.1@sha256:0ad20131fd9eb975bba03458b410628b059f174ed0e236b5456837d98cfc0973 /capture.py /serve.py /srv/
CMD ["python3", "/srv/serve.py"]
