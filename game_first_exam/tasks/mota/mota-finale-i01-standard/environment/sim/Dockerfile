# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.1@sha256:e1d307a6da5332639126b4c35adbd7729d4b41cb29a31b0061415f48c14ec542 /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.1@sha256:e1d307a6da5332639126b4c35adbd7729d4b41cb29a31b0061415f48c14ec542 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.1@sha256:e1d307a6da5332639126b4c35adbd7729d4b41cb29a31b0061415f48c14ec542 /boot.js /srv/boot.js
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.1@sha256:e1d307a6da5332639126b4c35adbd7729d4b41cb29a31b0061415f48c14ec542 /browser.js /srv/browser.js
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.1@sha256:e1d307a6da5332639126b4c35adbd7729d4b41cb29a31b0061415f48c14ec542 /engine.cjs /srv/engine.cjs
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.1@sha256:e1d307a6da5332639126b4c35adbd7729d4b41cb29a31b0061415f48c14ec542 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.1@sha256:e1d307a6da5332639126b4c35adbd7729d4b41cb29a31b0061415f48c14ec542 /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.1@sha256:e1d307a6da5332639126b4c35adbd7729d4b41cb29a31b0061415f48c14ec542 /native_game.py /srv/native_game.py
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.1@sha256:e1d307a6da5332639126b4c35adbd7729d4b41cb29a31b0061415f48c14ec542 /sources.json /srv/sources.json
COPY --from=ghcr.io/mll-lab-nu/efe:mota-files-0.4.1@sha256:e1d307a6da5332639126b4c35adbd7729d4b41cb29a31b0061415f48c14ec542 /spectator.py /srv/spectator.py
ADD --checksum=sha256:a048898222d785a2a5a1ee6adec3b0a64ea234d983ac809b0af10fbc16a3f9a4 https://h5mota.com/games/51/main.js /opt/mota/main.js
ADD --checksum=sha256:da9b88d66d1c55cd7d9194af09a3db016942c4fb26dfbfa5d14f2c934bba17f1 https://h5mota.com/games/51/libs/libs.min.js?v=5184 /opt/mota/libs.min.js
ADD --checksum=sha256:23469f22560e8afb2d94bd288983c179d3f44d3b95846f6e42749a3e427a70c7 https://h5mota.com/games/51/project/project.min.js?v=5184 /opt/mota/project.min.js
ADD --checksum=sha256:85f10c5aaadc873afecb2ab0fb25b5eb09f4ac4332768c64cd31f969e68e6def https://h5mota.com/games/51/project/floors.min.js?v=5184 /opt/mota/floors.min.js
ADD --checksum=sha256:4c09d32507760252ea4fd3364d4ec61639e88fd4887f02de667a44b4b90feb6e https://h5mota.com/games/51/libs/thirdparty/lz-string.min.js /opt/mota/lz-string.min.js
ADD --checksum=sha256:55b657b7820ee355bcb0ede31151f89dcb95745a00c507552ff498819543893e https://h5mota.com/games/51/libs/thirdparty/priority-queue.min.js /opt/mota/priority-queue.min.js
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
