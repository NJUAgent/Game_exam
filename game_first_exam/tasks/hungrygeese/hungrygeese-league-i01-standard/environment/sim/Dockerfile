# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:hungrygeese-files-0.5.1@sha256:d3805fda5f4580fd5b316dfe265dc67b12782d409938e7bd65bedc85076789aa /requirements.txt /srv/requirements.txt
ENV PYTHONHASHSEED=0 SDL_VIDEODRIVER=dummy OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:hungrygeese-files-0.5.1@sha256:d3805fda5f4580fd5b316dfe265dc67b12782d409938e7bd65bedc85076789aa /install_engine.py /srv/install_engine.py
RUN python /srv/install_engine.py /srv
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:hungrygeese-files-0.5.1@sha256:d3805fda5f4580fd5b316dfe265dc67b12782d409938e7bd65bedc85076789aa /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:hungrygeese-files-0.5.1@sha256:d3805fda5f4580fd5b316dfe265dc67b12782d409938e7bd65bedc85076789aa /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:hungrygeese-files-0.5.1@sha256:d3805fda5f4580fd5b316dfe265dc67b12782d409938e7bd65bedc85076789aa /bots.py /srv/bots.py
COPY --from=ghcr.io/mll-lab-nu/efe:hungrygeese-files-0.5.1@sha256:d3805fda5f4580fd5b316dfe265dc67b12782d409938e7bd65bedc85076789aa /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:hungrygeese-files-0.5.1@sha256:d3805fda5f4580fd5b316dfe265dc67b12782d409938e7bd65bedc85076789aa /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
