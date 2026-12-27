# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /UPSTREAM-LICENSE /srv/UPSTREAM-LICENSE
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /boards.json /srv/boards.json
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /collections.mjs /srv/collections.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /const.mjs /srv/const.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /direction.mjs /srv/direction.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /engine.mjs /srv/engine.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /full.mjs /srv/full.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /polarization.mjs /srv/polarization.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /print.mjs /srv/print.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /simulation.mjs /srv/simulation.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /tensor.mjs /srv/tensor.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:quantum-files-0.2.3@sha256:8e3e36257ea478491c834e743fddc5ae60b63fa3d9618b8c13319fa52aa127e2 /winning_status.mjs /srv/winning_status.mjs
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
