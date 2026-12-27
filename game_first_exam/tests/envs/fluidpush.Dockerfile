# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY game_first_exam/benchmarks/fluidpush/requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends libegl1=1.6.0-1 libgles2=1.6.0-1 libegl-mesa0=22.3.6-1+deb12u2 libgl1-mesa-dri=22.3.6-1+deb12u2 libllvm15=1:15.0.6-4+b1 gcc libc6-dev && pip install --no-cache-dir quickjs==1.19.4 && apt-get purge -y --auto-remove gcc libc6-dev && rm -rf /var/lib/apt/lists/*
ENV EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=true GALLIUM_DRIVER=llvmpipe GALLIUM_OVERRIDE_CPU_CAPS=sse2 LP_NATIVE_VECTOR_WIDTH=128 LP_NUM_THREADS=1
COPY game_first_exam/benchmarks/fluidpush/runtime_files.py /srv/runtime_files.py
RUN python /srv/runtime_files.py /opt/fluidpush
COPY game_first_exam/benchmarks/fluidpush/adapter.py /srv/adapter.py
COPY game_first_exam/benchmarks/fluidpush/flow.py /srv/flow.py
COPY game_first_exam/benchmarks/fluidpush/host.js /srv/host.js
COPY game_first_exam/benchmarks/fluidpush/instance_schema.py /srv/instance_schema.py
COPY game_first_exam/benchmarks/fluidpush/metric_rules.py /srv/metric_rules.py
COPY game_first_exam/benchmarks/fluidpush/spectator.py /srv/spectator.py
ENV PYTHONHASHSEED=0 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
ENV PYTHONPATH=/srv
WORKDIR /repo
