FROM game-tests:selenia-city
USER root
ENTRYPOINT []
ENV PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:selenia-city-files-0.5.0@sha256:67d418f166b2dea13ddae5f9b6cc2a87af03b4652c6f77dcaacfc8dcc51438a6 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:selenia-city-files-0.5.0@sha256:67d418f166b2dea13ddae5f9b6cc2a87af03b4652c6f77dcaacfc8dcc51438a6 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:scoreboard-files-0.1.0@sha256:74b89dafda370bc7d9878f090a2733e19e2a22930481e09145674f70bb581214 /scoreboard.py /srv/scoreboard.py
COPY --from=ghcr.io/mll-lab-nu/efe:selenia-city-files-0.5.0@sha256:67d418f166b2dea13ddae5f9b6cc2a87af03b4652c6f77dcaacfc8dcc51438a6 /maps/C3-E.json /native/config/C3-E.json
COPY instance.json /srv/instance.json
RUN mkdir -p /data && chown 10001 /data
USER 10001
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:live-replay-files-1.0.1@sha256:0ad20131fd9eb975bba03458b410628b059f174ed0e236b5456837d98cfc0973 /capture.py /serve.py /srv/
CMD ["python3", "/srv/serve.py"]
