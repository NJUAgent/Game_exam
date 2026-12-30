# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.2@sha256:189684288f9a72c5d20ca90a3c3c2196d873ea46afda32d49ca511383f12417b /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.2@sha256:189684288f9a72c5d20ca90a3c3c2196d873ea46afda32d49ca511383f12417b /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.2@sha256:189684288f9a72c5d20ca90a3c3c2196d873ea46afda32d49ca511383f12417b /boot.js /srv/boot.js
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.2@sha256:189684288f9a72c5d20ca90a3c3c2196d873ea46afda32d49ca511383f12417b /browser.js /srv/browser.js
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.2@sha256:189684288f9a72c5d20ca90a3c3c2196d873ea46afda32d49ca511383f12417b /engine.cjs /srv/engine.cjs
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.2@sha256:189684288f9a72c5d20ca90a3c3c2196d873ea46afda32d49ca511383f12417b /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.2@sha256:189684288f9a72c5d20ca90a3c3c2196d873ea46afda32d49ca511383f12417b /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.2@sha256:189684288f9a72c5d20ca90a3c3c2196d873ea46afda32d49ca511383f12417b /native_game.py /srv/native_game.py
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.2@sha256:189684288f9a72c5d20ca90a3c3c2196d873ea46afda32d49ca511383f12417b /sources.json /srv/sources.json
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.2@sha256:189684288f9a72c5d20ca90a3c3c2196d873ea46afda32d49ca511383f12417b /spectator.py /srv/spectator.py
COPY --from=localhost/game-exam-assets/mota:5184@sha256:646d4fdbb706aa4a7813d4f3e02fd57b12080a081972835da66f1fc33f203af4 / /opt/mota/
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
