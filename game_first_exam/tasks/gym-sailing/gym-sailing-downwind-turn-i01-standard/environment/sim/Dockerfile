FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
COPY --from=ghcr.io/mll-lab-nu/efe:gym-sailing-files-2.0.0@sha256:1ef29935e3c8373db59448e9e683608849352ca369de9ea30463bec8d0f96ddd /requirements.txt /runtime-requirements.txt /srv/
RUN pip install --no-cache-dir --only-binary=:all: --no-deps -r /srv/runtime-requirements.txt \
    && pip install --no-cache-dir --only-binary=:all: --no-deps -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:gym-sailing-files-2.0.0@sha256:1ef29935e3c8373db59448e9e683608849352ca369de9ea30463bec8d0f96ddd /adapter.py /instance_schema.py /metric_rules.py /srv/
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
