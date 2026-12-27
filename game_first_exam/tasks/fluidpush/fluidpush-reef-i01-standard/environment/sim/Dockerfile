# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:fluidpush-files-0.3.2@sha256:25ebd4e7cd39d985e3115c6cf0f4bedd06037416d4dd397d4f00cbdd86fbd14c /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends libegl1=1.6.0-1 libgles2=1.6.0-1 libegl-mesa0=22.3.6-1+deb12u2 libgl1-mesa-dri=22.3.6-1+deb12u2 libllvm15=1:15.0.6-4+b1 gcc libc6-dev && pip install --no-cache-dir quickjs==1.19.4 && apt-get purge -y --auto-remove gcc libc6-dev && rm -rf /var/lib/apt/lists/*
ENV EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=true GALLIUM_DRIVER=llvmpipe GALLIUM_OVERRIDE_CPU_CAPS=sse2 LP_NATIVE_VECTOR_WIDTH=128 LP_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:fluidpush-files-0.3.2@sha256:25ebd4e7cd39d985e3115c6cf0f4bedd06037416d4dd397d4f00cbdd86fbd14c /runtime_files.py /srv/runtime_files.py
RUN python /srv/runtime_files.py /opt/fluidpush
COPY --from=ghcr.io/mll-lab-nu/efe:fluidpush-files-0.3.2@sha256:25ebd4e7cd39d985e3115c6cf0f4bedd06037416d4dd397d4f00cbdd86fbd14c /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:fluidpush-files-0.3.2@sha256:25ebd4e7cd39d985e3115c6cf0f4bedd06037416d4dd397d4f00cbdd86fbd14c /flow.py /srv/flow.py
COPY --from=ghcr.io/mll-lab-nu/efe:fluidpush-files-0.3.2@sha256:25ebd4e7cd39d985e3115c6cf0f4bedd06037416d4dd397d4f00cbdd86fbd14c /host.js /srv/host.js
COPY --from=ghcr.io/mll-lab-nu/efe:fluidpush-files-0.3.2@sha256:25ebd4e7cd39d985e3115c6cf0f4bedd06037416d4dd397d4f00cbdd86fbd14c /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:fluidpush-files-0.3.2@sha256:25ebd4e7cd39d985e3115c6cf0f4bedd06037416d4dd397d4f00cbdd86fbd14c /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:fluidpush-files-0.3.2@sha256:25ebd4e7cd39d985e3115c6cf0f4bedd06037416d4dd397d4f00cbdd86fbd14c /spectator.py /srv/spectator.py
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
