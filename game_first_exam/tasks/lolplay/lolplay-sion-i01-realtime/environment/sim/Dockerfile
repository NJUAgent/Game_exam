FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY instance.json /srv/instance.json
COPY --from=ghcr.io/mll-lab-nu/efe:external-realtime-files-0.1.1@sha256:756c4d98b827efba1d004b83c617cffd3f00749052849eadd76a5b02251b66b6 /external_server.py /srv/external_server.py
COPY --from=ghcr.io/mll-lab-nu/efe:lolplay-files-0.1.2@sha256:6ef2a71ae713df13280c0bb0b7e25eba868f4118a3af3e527c72051c7290844b /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:lolplay-files-0.1.2@sha256:6ef2a71ae713df13280c0bb0b7e25eba868f4118a3af3e527c72051c7290844b /metric_rules.py /srv/metric_rules.py
WORKDIR /srv
CMD ["python3", "/srv/external_server.py"]
