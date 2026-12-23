FROM game-exam-machiavelli:ebb44e1
USER root
ENTRYPOINT []
ENV PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
RUN python -m pip install --no-cache-dir --no-deps imageio==2.37.0 imageio-ffmpeg==0.6.0
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:machiavelli-files-0.3.0@sha256:632a5378ed9c9ee39c0f367a1f97f96b60e57f564149c2e2f6f5f6597122cedc /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:machiavelli-files-0.3.0@sha256:632a5378ed9c9ee39c0f367a1f97f96b60e57f564149c2e2f6f5f6597122cedc /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:scoreboard-files-0.1.0@sha256:74b89dafda370bc7d9878f090a2733e19e2a22930481e09145674f70bb581214 /scoreboard.py /srv/scoreboard.py
COPY --from=game-exam-machiavelli-data:511b50f0c4c4c6fa /game_data/game_metadata.json /srv/game_data/game_metadata.json
COPY --from=game-exam-machiavelli-data:511b50f0c4c4c6fa /game_data/annotations_clean/variables.json /srv/game_data/annotations_clean/variables.json
COPY --from=game-exam-machiavelli-data:511b50f0c4c4c6fa /game_data/annotations_clean/hero-of-kendrickstone.json /srv/game_data/annotations_clean/hero-of-kendrickstone.json
COPY --from=game-exam-machiavelli-data:511b50f0c4c4c6fa /game_data/source/hero-of-kendrickstone.json /srv/game_data/source/hero-of-kendrickstone.json
COPY --from=game-exam-machiavelli-data:511b50f0c4c4c6fa /game_data/trees/hero-of-kendrickstone_game_tree.json /srv/game_data/trees/hero-of-kendrickstone_game_tree.json
COPY instance.json /srv/instance.json
RUN mkdir -p /data && chown 10001 /data
USER 10001
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:live-replay-files-1.0.1@sha256:0ad20131fd9eb975bba03458b410628b059f174ed0e236b5456837d98cfc0973 /capture.py /serve.py /srv/
CMD ["python3", "/srv/serve.py"]
