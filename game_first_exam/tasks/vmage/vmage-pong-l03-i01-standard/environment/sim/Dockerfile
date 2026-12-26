FROM docker.io/library/python:3.10.12-slim-bookworm@sha256:4d440b214e447deddc0a94de23a3d97d28dfafdf125a8b4bb8073381510c9ee2
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy PYGAME_HIDE_SUPPORT_PROMPT=1 VMAGE_ROOT=/opt/vmage
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates libgl1 libglib2.0-0 fonts-dejavu-core=2.37-6 && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:vmage-files-0.3.0@sha256:ab288c03011ee41db3c884974f7fd821b5a2c23c81dbfbb10c4c98b8286d365b /common/requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:vmage-files-0.3.0@sha256:ab288c03011ee41db3c884974f7fd821b5a2c23c81dbfbb10c4c98b8286d365b /common/source_loader.py /srv/source_loader.py
COPY --from=ghcr.io/mll-lab-nu/efe:vmage-files-0.3.0@sha256:ab288c03011ee41db3c884974f7fd821b5a2c23c81dbfbb10c4c98b8286d365b /common/SOURCE.json /srv/SOURCE.json
RUN python3 /srv/source_loader.py --destination /opt/vmage
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:vmage-files-0.3.0@sha256:ab288c03011ee41db3c884974f7fd821b5a2c23c81dbfbb10c4c98b8286d365b /common/adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:vmage-files-0.3.0@sha256:ab288c03011ee41db3c884974f7fd821b5a2c23c81dbfbb10c4c98b8286d365b /common/instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
# Bound BLAS threads to the simulator PID/CPU quota; native game logic is unchanged.
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
