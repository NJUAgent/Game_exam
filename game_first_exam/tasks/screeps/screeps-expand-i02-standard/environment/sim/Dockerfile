FROM game-tests:screeps
USER root
# The native storage process resolves localhost independently of its IPv4 client.
RUN echo "precedence ::ffff:127.0.0.1/128 100" >> /etc/gai.conf
ENTRYPOINT []
ENV PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:screeps-files-0.6.1@sha256:cf1799d7acca78c3b0cc74e5e1957c5798c568764c35ce7fd5d349c38040ba3d /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:screeps-files-0.6.1@sha256:cf1799d7acca78c3b0cc74e5e1957c5798c568764c35ce7fd5d349c38040ba3d /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:screeps-files-0.6.1@sha256:cf1799d7acca78c3b0cc74e5e1957c5798c568764c35ce7fd5d349c38040ba3d /engine.cjs /srv/engine.cjs
COPY --from=ghcr.io/mll-lab-nu/efe:screeps-files-0.6.1@sha256:cf1799d7acca78c3b0cc74e5e1957c5798c568764c35ce7fd5d349c38040ba3d /team.js /srv/team.js
COPY instance.json /srv/instance.json
RUN mkdir -p /data && chown 10001 /data
ENV SCREEPS_ROOM_LOG=/data/room.jsonl
USER 10001
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:live-replay-files-1.0.1@sha256:0ad20131fd9eb975bba03458b410628b059f174ed0e236b5456837d98cfc0973 /capture.py /serve.py /srv/
CMD ["python3", "/srv/serve.py"]
