# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:halite-files-0.7.1@sha256:29914d2835a2d01fbae90895fac836c03565f2b4e3f7596b4e03c7c4a3d0cefb /requirements.txt /srv/requirements.txt
ENV PYTHONHASHSEED=0 SDL_VIDEODRIVER=dummy OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:halite-files-0.7.1@sha256:29914d2835a2d01fbae90895fac836c03565f2b4e3f7596b4e03c7c4a3d0cefb /install_engine.py /srv/install_engine.py
RUN python /srv/install_engine.py /srv
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:halite-files-0.7.1@sha256:29914d2835a2d01fbae90895fac836c03565f2b4e3f7596b4e03c7c4a3d0cefb /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:halite-files-0.7.1@sha256:29914d2835a2d01fbae90895fac836c03565f2b4e3f7596b4e03c7c4a3d0cefb /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:halite-files-0.7.1@sha256:29914d2835a2d01fbae90895fac836c03565f2b4e3f7596b4e03c7c4a3d0cefb /opponents.py /srv/opponents.py
COPY --from=ghcr.io/mll-lab-nu/efe:halite-files-0.7.1@sha256:29914d2835a2d01fbae90895fac836c03565f2b4e3f7596b4e03c7c4a3d0cefb /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:halite-files-0.7.1@sha256:29914d2835a2d01fbae90895fac836c03565f2b4e3f7596b4e03c7c4a3d0cefb /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
