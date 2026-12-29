FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:open-spiel-files-0.9.0@sha256:29b4909fe8b54a1d2047fd7c8bb8918ec2ac0b811b6cf0b53c73e4daba890699 /open_spiel/requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --only-binary=:all: --no-deps -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:open-spiel-files-0.9.0@sha256:29b4909fe8b54a1d2047fd7c8bb8918ec2ac0b811b6cf0b53c73e4daba890699 /open_spiel/spiel_adapter.py /open_spiel/spiel_server.py /open_spiel/opponent.py /dots-and-boxes/adapter.py /dots-and-boxes/instance_schema.py /srv/
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/spiel_server.py"]
