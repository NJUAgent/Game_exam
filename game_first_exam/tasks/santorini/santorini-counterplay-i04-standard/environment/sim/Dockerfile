FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 MPLBACKEND=Agg PYTHONPATH=/srv/native
COPY --from=ghcr.io/mll-lab-nu/efe:gamebench-files-0.6.1@sha256:8b34d8cc5f0fc7f631d0128cae8e64b1339726fb94d5333404449aa2975d3fc2 /gamebench/requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --only-binary=:all: --no-deps -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:gamebench-files-0.6.1@sha256:8b34d8cc5f0fc7f631d0128cae8e64b1339726fb94d5333404449aa2975d3fc2 /gamebench/match_adapter.py /gamebench/match_server.py /gamebench/search.py /santorini/adapter.py /santorini/instance_schema.py /santorini/santorini_search.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:gamebench-files-0.6.1@sha256:8b34d8cc5f0fc7f631d0128cae8e64b1339726fb94d5333404449aa2975d3fc2 /gamebench/native/ /srv/native/
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/match_server.py"]
