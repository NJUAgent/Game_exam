FROM game-exam-qwop:1.0.1-runtime
USER root
ENV PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:qwop-files-0.4.0@sha256:a49caaee2b293ef8762bf38c7faa3400715d04e35d71ef90a5b3dbe87f66fd0d /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:qwop-files-0.4.0@sha256:a49caaee2b293ef8762bf38c7faa3400715d04e35d71ef90a5b3dbe87f66fd0d /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:qwop-files-0.4.0@sha256:a49caaee2b293ef8762bf38c7faa3400715d04e35d71ef90a5b3dbe87f66fd0d /metric_rules.py /srv/metric_rules.py
COPY instance.json /srv/instance.json
RUN mkdir -p /data && chown qwop /data
USER qwop
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:live-replay-files-1.0.1@sha256:0ad20131fd9eb975bba03458b410628b059f174ed0e236b5456837d98cfc0973 /capture.py /serve.py /srv/
CMD ["python3", "/srv/serve.py"]
