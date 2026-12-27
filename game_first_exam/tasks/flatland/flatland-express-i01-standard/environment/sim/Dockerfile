# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:flatland-files-0.5.1@sha256:42ffd7bd494c286fb550bd584dad0abd512669ee4b1b78bfc8f788ac81cf57ee /requirements.txt /srv/requirements.txt
ENV PYTHONHASHSEED=0 SDL_VIDEODRIVER=dummy OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates build-essential git cmake perl zlib1g-dev && rm -rf /var/lib/apt/lists/*
RUN pip install --index-url https://pypi.tuna.tsinghua.edu.cn/simple --timeout 90 --no-cache-dir -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:flatland-files-0.5.1@sha256:42ffd7bd494c286fb550bd584dad0abd512669ee4b1b78bfc8f788ac81cf57ee /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:flatland-files-0.5.1@sha256:42ffd7bd494c286fb550bd584dad0abd512669ee4b1b78bfc8f788ac81cf57ee /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:flatland-files-0.5.1@sha256:42ffd7bd494c286fb550bd584dad0abd512669ee4b1b78bfc8f788ac81cf57ee /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:flatland-files-0.5.1@sha256:42ffd7bd494c286fb550bd584dad0abd512669ee4b1b78bfc8f788ac81cf57ee /service_rules.py /srv/service_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:flatland-files-0.5.1@sha256:42ffd7bd494c286fb550bd584dad0abd512669ee4b1b78bfc8f788ac81cf57ee /services.json /srv/services.json
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
