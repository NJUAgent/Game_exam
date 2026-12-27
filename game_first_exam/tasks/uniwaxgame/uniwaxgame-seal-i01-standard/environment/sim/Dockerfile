# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:uniwaxgame-files-0.2.3@sha256:310415f49bd13d3c24cd02e7f13edf4e638cf7475ca1088e37739f29bdeeb6ae /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:uniwaxgame-files-0.2.3@sha256:310415f49bd13d3c24cd02e7f13edf4e638cf7475ca1088e37739f29bdeeb6ae /runtime_files.py /srv/runtime_files.py
RUN python /srv/runtime_files.py /opt/uniwaxgame
COPY --from=ghcr.io/mll-lab-nu/efe:uniwaxgame-files-0.2.3@sha256:310415f49bd13d3c24cd02e7f13edf4e638cf7475ca1088e37739f29bdeeb6ae /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:uniwaxgame-files-0.2.3@sha256:310415f49bd13d3c24cd02e7f13edf4e638cf7475ca1088e37739f29bdeeb6ae /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:uniwaxgame-files-0.2.3@sha256:310415f49bd13d3c24cd02e7f13edf4e638cf7475ca1088e37739f29bdeeb6ae /island.cjs /srv/island.cjs
COPY --from=ghcr.io/mll-lab-nu/efe:uniwaxgame-files-0.2.3@sha256:310415f49bd13d3c24cd02e7f13edf4e638cf7475ca1088e37739f29bdeeb6ae /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:uniwaxgame-files-0.2.3@sha256:310415f49bd13d3c24cd02e7f13edf4e638cf7475ca1088e37739f29bdeeb6ae /spectator.py /srv/spectator.py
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
