# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:mirrorisles-files-0.4.1@sha256:c20895e4f92429f99ef20313b36b4a415bfb646ebd796d3bb1e3dc4c101de527 /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:mirrorisles-files-0.4.1@sha256:c20895e4f92429f99ef20313b36b4a415bfb646ebd796d3bb1e3dc4c101de527 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:mirrorisles-files-0.4.1@sha256:c20895e4f92429f99ef20313b36b4a415bfb646ebd796d3bb1e3dc4c101de527 /causeway.txt /srv/causeway.txt
COPY --from=ghcr.io/mll-lab-nu/efe:mirrorisles-files-0.4.1@sha256:c20895e4f92429f99ef20313b36b4a415bfb646ebd796d3bb1e3dc4c101de527 /lagoon.txt /srv/lagoon.txt
COPY --from=ghcr.io/mll-lab-nu/efe:mirrorisles-files-0.4.1@sha256:c20895e4f92429f99ef20313b36b4a415bfb646ebd796d3bb1e3dc4c101de527 /engine.cjs /srv/engine.cjs
COPY --from=ghcr.io/mll-lab-nu/efe:mirrorisles-files-0.4.1@sha256:c20895e4f92429f99ef20313b36b4a415bfb646ebd796d3bb1e3dc4c101de527 /foundry.txt /srv/foundry.txt
COPY --from=ghcr.io/mll-lab-nu/efe:mirrorisles-files-0.4.1@sha256:c20895e4f92429f99ef20313b36b4a415bfb646ebd796d3bb1e3dc4c101de527 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:mirrorisles-files-0.4.1@sha256:c20895e4f92429f99ef20313b36b4a415bfb646ebd796d3bb1e3dc4c101de527 /native_game.py /srv/native_game.py
COPY --from=ghcr.io/mll-lab-nu/efe:mirrorisles-files-0.4.1@sha256:c20895e4f92429f99ef20313b36b4a415bfb646ebd796d3bb1e3dc4c101de527 /spectator.py /srv/spectator.py
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
ADD --checksum=sha256:d723e10fa51bd55096fa7857c26f1a22e59c5241646135d8e2b93aed59c707cd https://alan.draknek.org/games/puzzlescript/js/puzzlescript-2025-12-16.js /opt/mirror/mirror-engine.js
ADD --checksum=sha256:2b80842361900b41b86591e0899fc4251b8e05ed73631485c512a47248b916d4 https://gist.githubusercontent.com/Draknek/219a7db6511dad557b84/raw/f93419785957763e4bacab710ce9551b01a7b99a/script.txt /opt/mirror/mirrors.txt
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
