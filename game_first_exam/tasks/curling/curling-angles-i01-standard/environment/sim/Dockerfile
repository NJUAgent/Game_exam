# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.2.4@sha256:01260ae4f8fe1864d666b1ab52aa21b289d78534c83e8ab2e60555d211c8f250 /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.2.4@sha256:01260ae4f8fe1864d666b1ab52aa21b289d78534c83e8ab2e60555d211c8f250 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.2.4@sha256:01260ae4f8fe1864d666b1ab52aa21b289d78534c83e8ab2e60555d211c8f250 /engine.mjs /srv/engine.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.2.4@sha256:01260ae4f8fe1864d666b1ab52aa21b289d78534c83e8ab2e60555d211c8f250 /events.py /srv/events.py
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.2.4@sha256:01260ae4f8fe1864d666b1ab52aa21b289d78534c83e8ab2e60555d211c8f250 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.2.4@sha256:01260ae4f8fe1864d666b1ab52aa21b289d78534c83e8ab2e60555d211c8f250 /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.2.4@sha256:01260ae4f8fe1864d666b1ab52aa21b289d78534c83e8ab2e60555d211c8f250 /native.mjs /srv/native.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.2.4@sha256:01260ae4f8fe1864d666b1ab52aa21b289d78534c83e8ab2e60555d211c8f250 /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:curling-files-0.2.4@sha256:01260ae4f8fe1864d666b1ab52aa21b289d78534c83e8ab2e60555d211c8f250 /upstream.json /srv/upstream.json
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=localhost/game-exam-assets/curling:v1@sha256:d4faf602a8429f53f02b5fdfe513ae3bbd496c2563a0c096bb21e135cb907798 / /opt/game/
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
