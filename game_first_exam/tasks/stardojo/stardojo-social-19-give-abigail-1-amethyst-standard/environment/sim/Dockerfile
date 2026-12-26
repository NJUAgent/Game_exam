FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:97983fa8cc88343512862c62307159a82261c3528dc025f79e5a3f7af43e50b4
ENV MPLBACKEND=Agg MPLCONFIGDIR=/tmp/matplotlib PYTHONUNBUFFERED=1 SDL_VIDEODRIVER=x11 SDL_AUDIODRIVER=dummy DOTNET_PROCESSOR_COUNT=3 LP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:stardojo-files-0.2.8@sha256:a2096cdc5b79163ff492f0becc607a9e2aa97212f90fa360ff9c37bb7737cc12 /requirements.txt /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends xvfb xauth libgl1 libgl1-mesa-dri libglib2.0-0 libopenal1 libasound2 libx11-6 libxcursor1 libxi6 libxrandr2 libsdl2-2.0-0 libicu72 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:stardojo-files-0.2.8@sha256:a2096cdc5b79163ff492f0becc607a9e2aa97212f90fa360ff9c37bb7737cc12 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:stardojo-files-0.2.8@sha256:a2096cdc5b79163ff492f0becc607a9e2aa97212f90fa360ff9c37bb7737cc12 /vendor/ /srv/vendor/
COPY --from=ghcr.io/mll-lab-nu/efe:stardojo-files-0.2.8@sha256:a2096cdc5b79163ff492f0becc607a9e2aa97212f90fa360ff9c37bb7737cc12 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:stardojo-files-0.2.8@sha256:a2096cdc5b79163ff492f0becc607a9e2aa97212f90fa360ff9c37bb7737cc12 /catalog.json /srv/catalog.json
COPY --from=localhost/stardojo-assets:1.6.15.24356-smapi4.5.2-mod1.0.1 /opt/stardew-assets/ /opt/stardew-assets/
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
