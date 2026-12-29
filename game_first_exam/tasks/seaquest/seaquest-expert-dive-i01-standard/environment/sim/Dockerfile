FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
COPY --from=ghcr.io/mll-lab-nu/efe:ale-files-0.8.0@sha256:8f280441f745b5cb7d22950a4419b9f04fac9eeee74dbea29a432da02117d6fd /ale/requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --only-binary=:all: --no-deps -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /grade.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:ale-files-0.8.0@sha256:8f280441f745b5cb7d22950a4419b9f04fac9eeee74dbea29a432da02117d6fd /ale/ale_adapter.py /ale/ale_schema.py /seaquest/adapter.py /seaquest/instance_schema.py /srv/
COPY instance.json /srv/instance.json
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:ale-files-0.8.0@sha256:8f280441f745b5cb7d22950a4419b9f04fac9eeee74dbea29a432da02117d6fd /ale/attempt_relay.py /ale/submit.py /ale/ale_metrics.py /seaquest/metric_rules.py /srv/
CMD ["python3", "/srv/attempt_relay.py"]
