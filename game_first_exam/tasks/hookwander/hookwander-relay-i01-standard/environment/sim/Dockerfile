# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:hookwander-files-0.1.1@sha256:6ba91a508289388aacdd300b2ea6ee50c47e67f8897828daa22afd31c8f26ef0 /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN python -m playwright install --with-deps --only-shell chromium
COPY --from=ghcr.io/mll-lab-nu/efe:hookwander-files-0.1.1@sha256:6ba91a508289388aacdd300b2ea6ee50c47e67f8897828daa22afd31c8f26ef0 /runtime_files.py /srv/runtime_files.py
RUN python /srv/runtime_files.py /opt/hookwander
COPY --from=ghcr.io/mll-lab-nu/efe:hookwander-files-0.1.1@sha256:6ba91a508289388aacdd300b2ea6ee50c47e67f8897828daa22afd31c8f26ef0 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:hookwander-files-0.1.1@sha256:6ba91a508289388aacdd300b2ea6ee50c47e67f8897828daa22afd31c8f26ef0 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:hookwander-files-0.1.1@sha256:6ba91a508289388aacdd300b2ea6ee50c47e67f8897828daa22afd31c8f26ef0 /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:hookwander-files-0.1.1@sha256:6ba91a508289388aacdd300b2ea6ee50c47e67f8897828daa22afd31c8f26ef0 /openings.json /srv/openings.json
COPY --from=ghcr.io/mll-lab-nu/efe:hookwander-files-0.1.1@sha256:6ba91a508289388aacdd300b2ea6ee50c47e67f8897828daa22afd31c8f26ef0 /browser.js /srv/browser.js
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
