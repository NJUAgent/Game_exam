FROM game-tests:powderworld
USER root
ENTRYPOINT []
ENV PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:powderworld-files-0.5.0@sha256:12a4f9990d87765ef636b976215a4faa2e303486eab2dcb5f4aaab6a540765ac /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:powderworld-files-0.5.0@sha256:12a4f9990d87765ef636b976215a4faa2e303486eab2dcb5f4aaab6a540765ac /settlement.py /srv/settlement.py
COPY --from=ghcr.io/mll-lab-nu/efe:powderworld-files-0.5.0@sha256:12a4f9990d87765ef636b976215a4faa2e303486eab2dcb5f4aaab6a540765ac /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
RUN mkdir -p /data && chown 10001 /data
USER 10001
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:live-replay-files-1.0.0@sha256:672ac616eae7623894f797a6de10b68cc86009584e791512cd5de390c5a67a08 /capture.py /serve.py /srv/
CMD ["python3", "/srv/serve.py"]
