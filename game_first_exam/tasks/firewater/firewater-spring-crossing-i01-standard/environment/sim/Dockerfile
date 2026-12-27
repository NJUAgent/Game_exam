FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
COPY --from=ghcr.io/mll-lab-nu/efe:firewater-files-0.4.1@sha256:38fcd73e851cc2d847093160f963447d9297e07d5f5b7ec3cbe4aa0d31a5b4d9 /requirements.txt /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:firewater-files-0.4.1@sha256:38fcd73e851cc2d847093160f963447d9297e07d5f5b7ec3cbe4aa0d31a5b4d9 /adapter.py /srv/adapter.py
RUN python -m playwright install --with-deps --only-shell chromium
RUN git init /tmp/upstream && cd /tmp/upstream && git remote add origin https://github.com/gameworld-project/GameWorld-Games.git && git sparse-checkout init --cone && git sparse-checkout set benchmark/12_fireboy-and-watergirl && git fetch --depth=1 --filter=blob:none origin e5ddb16df85b91a1d17bb0577621cc7c5e65d738 && git checkout --detach FETCH_HEAD && mv benchmark/12_fireboy-and-watergirl /srv/game && rm -rf /tmp/upstream
COPY --from=ghcr.io/mll-lab-nu/efe:firewater-files-0.4.1@sha256:38fcd73e851cc2d847093160f963447d9297e07d5f5b7ec3cbe4aa0d31a5b4d9 /instance_schema.py /srv/instance_schema.py
# Keep the evidence recorder within the existing 128-process simulator limit.
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
RUN ff="$(python3 -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" \
    && ln -s "$ff" /srv/ffmpeg-native \
    && printf '%s\n' '#!/bin/bash' \
      'if [[ "${!#}" == *.mp4 ]]; then' \
      '    exec /srv/ffmpeg-native -cpucount 1 -filter_threads 1 "${@:1:$#-1}" -threads 1 "${!#}"' \
      'fi' \
      'exec /srv/ffmpeg-native "$@"' > /srv/ffmpeg-serial \
    && chmod 755 /srv/ffmpeg-serial
ENV IMAGEIO_FFMPEG_EXE=/srv/ffmpeg-serial
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
