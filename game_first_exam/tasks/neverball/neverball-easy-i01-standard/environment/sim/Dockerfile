# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:neverball-files-0.4.1@sha256:575df897db59e95ca989cfafd3a7f3bcaff978aac9f95392035ca058c68110e3 /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:neverball-files-0.4.1@sha256:575df897db59e95ca989cfafd3a7f3bcaff978aac9f95392035ca058c68110e3 /GPL-2.0.txt /srv/GPL-2.0.txt
COPY --from=ghcr.io/mll-lab-nu/efe:neverball-files-0.4.1@sha256:575df897db59e95ca989cfafd3a7f3bcaff978aac9f95392035ca058c68110e3 /GPL-3.0.txt /srv/GPL-3.0.txt
COPY --from=ghcr.io/mll-lab-nu/efe:neverball-files-0.4.1@sha256:575df897db59e95ca989cfafd3a7f3bcaff978aac9f95392035ca058c68110e3 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:neverball-files-0.4.1@sha256:575df897db59e95ca989cfafd3a7f3bcaff978aac9f95392035ca058c68110e3 /build.py /srv/build.py
COPY --from=ghcr.io/mll-lab-nu/efe:neverball-files-0.4.1@sha256:575df897db59e95ca989cfafd3a7f3bcaff978aac9f95392035ca058c68110e3 /dimensions.json /srv/dimensions.json
COPY --from=ghcr.io/mll-lab-nu/efe:neverball-files-0.4.1@sha256:575df897db59e95ca989cfafd3a7f3bcaff978aac9f95392035ca058c68110e3 /driver.c /srv/driver.c
COPY --from=ghcr.io/mll-lab-nu/efe:neverball-files-0.4.1@sha256:575df897db59e95ca989cfafd3a7f3bcaff978aac9f95392035ca058c68110e3 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:neverball-files-0.4.1@sha256:575df897db59e95ca989cfafd3a7f3bcaff978aac9f95392035ca058c68110e3 /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:neverball-files-0.4.1@sha256:575df897db59e95ca989cfafd3a7f3bcaff978aac9f95392035ca058c68110e3 /source.tar.gz /srv/source.tar.gz
COPY --from=ghcr.io/mll-lab-nu/efe:neverball-files-0.4.1@sha256:575df897db59e95ca989cfafd3a7f3bcaff978aac9f95392035ca058c68110e3 /spectator.py /srv/spectator.py
RUN python /srv/build.py /opt/neverball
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
