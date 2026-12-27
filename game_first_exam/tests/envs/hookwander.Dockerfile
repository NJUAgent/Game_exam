# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY game_first_exam/benchmarks/hookwander/requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN python -m playwright install --with-deps --only-shell chromium
COPY game_first_exam/benchmarks/hookwander/runtime_files.py /srv/runtime_files.py
RUN python /srv/runtime_files.py /opt/hookwander
COPY game_first_exam/benchmarks/hookwander/browser.js /srv/browser.js
COPY game_first_exam/benchmarks/hookwander/openings.json /srv/openings.json
COPY game_first_exam/benchmarks/hookwander/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/hookwander/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/hookwander/metric_rules.py /srv/metric_rules.py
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
ENV PYTHONPATH=/srv
WORKDIR /repo
