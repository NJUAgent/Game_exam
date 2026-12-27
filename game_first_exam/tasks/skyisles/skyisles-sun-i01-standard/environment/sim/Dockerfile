# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:skyisles-files-0.2.1@sha256:3a1b309802e6196eade43235b31d46f92a15fee6059e696d7c10e70f99378718 /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:skyisles-files-0.2.1@sha256:3a1b309802e6196eade43235b31d46f92a15fee6059e696d7c10e70f99378718 /UPSTREAM-LICENSE /srv/UPSTREAM-LICENSE
COPY --from=ghcr.io/mll-lab-nu/efe:skyisles-files-0.2.1@sha256:3a1b309802e6196eade43235b31d46f92a15fee6059e696d7c10e70f99378718 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:skyisles-files-0.2.1@sha256:3a1b309802e6196eade43235b31d46f92a15fee6059e696d7c10e70f99378718 /engine.mjs /srv/engine.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:skyisles-files-0.2.1@sha256:3a1b309802e6196eade43235b31d46f92a15fee6059e696d7c10e70f99378718 /install_three.py /srv/install_three.py
COPY --from=ghcr.io/mll-lab-nu/efe:skyisles-files-0.2.1@sha256:3a1b309802e6196eade43235b31d46f92a15fee6059e696d7c10e70f99378718 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:skyisles-files-0.2.1@sha256:3a1b309802e6196eade43235b31d46f92a15fee6059e696d7c10e70f99378718 /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:skyisles-files-0.2.1@sha256:3a1b309802e6196eade43235b31d46f92a15fee6059e696d7c10e70f99378718 /native.mjs /srv/native.mjs
COPY --from=ghcr.io/mll-lab-nu/efe:skyisles-files-0.2.1@sha256:3a1b309802e6196eade43235b31d46f92a15fee6059e696d7c10e70f99378718 /spectator.py /srv/spectator.py
RUN python /srv/install_three.py /srv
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
