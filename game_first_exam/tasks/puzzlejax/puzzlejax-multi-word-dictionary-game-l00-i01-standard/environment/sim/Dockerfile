FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONHASHSEED=0 JAX_PLATFORMS=cpu OMP_NUM_THREADS=2 XLA_FLAGS="--xla_cpu_multi_thread_eigen=false intra_op_parallelism_threads=2" MPLBACKEND=Agg MPLCONFIGDIR=/tmp/matplotlib PYTHONUNBUFFERED=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
COPY --from=ghcr.io/mll-lab-nu/efe:puzzlejax-files-0.1.4@sha256:0270ff067b2d118859131ca6ecd0b8d5b45230b74baf0a7215f8f76946581cee /requirements-cpu.txt /srv/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.9.1@sha256:2cae9c66958538e3dec66128bd2b614cfd88f73cc528198bf88faeb5b26d4ad1 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:puzzlejax-files-0.1.4@sha256:0270ff067b2d118859131ca6ecd0b8d5b45230b74baf0a7215f8f76946581cee /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:puzzlejax-files-0.1.4@sha256:0270ff067b2d118859131ca6ecd0b8d5b45230b74baf0a7215f8f76946581cee /vendor/ /srv/vendor/
COPY --from=ghcr.io/mll-lab-nu/efe:puzzlejax-files-0.1.4@sha256:0270ff067b2d118859131ca6ecd0b8d5b45230b74baf0a7215f8f76946581cee /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
