FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN apt-get update && apt-get install -y --no-install-recommends bash curl git nodejs npm ca-certificates \
    && rm -rf /var/lib/apt/lists/*

ENV PYTHONUNBUFFERED=1 MPLBACKEND=Agg
# Native poke-env fork (VGC doubles support) and pinned runtime deps.
COPY --from=ghcr.io/mll-lab-nu/efe:vgc-files-0.5.1@sha256:15dc2749e63177a848a1677e2f8f2ceef8355363acfed902adf5192d6beeb525 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt

# Pin the native Pokemon Showdown simulator to the vgc-bench submodule commit.
ADD --checksum=sha256:c13eaa1ec1c87844e871797d675d8f8fc00f922745428fe75b4d48486bfe38aa https://codeload.github.com/cameronangliss/pokemon-showdown/zip/913da3602a3aa1db79f9fdc5d5222eaf8d39569d /tmp/showdown.zip
RUN python3 -m zipfile -e /tmp/showdown.zip /srv/ \
    && mv /srv/pokemon-showdown-913da3602a3aa1db79f9fdc5d5222eaf8d39569d /srv/pokemon-showdown \
    && cd /srv/pokemon-showdown \
    && cp config/config-example.js config/config.js \
    && echo "exports.bindaddress = '127.0.0.1';" >> config/config.js \
    && npm install --no-audit --no-fund && node build

# Trusted game service and shared runtime files.
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:vgc-files-0.5.1@sha256:15dc2749e63177a848a1677e2f8f2ceef8355363acfed902adf5192d6beeb525 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:vgc-files-0.5.1@sha256:15dc2749e63177a848a1677e2f8f2ceef8355363acfed902adf5192d6beeb525 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:vgc-files-0.5.1@sha256:15dc2749e63177a848a1677e2f8f2ceef8355363acfed902adf5192d6beeb525 /vgc_bench /srv/vgc_bench
COPY --from=ghcr.io/mll-lab-nu/efe:vgc-files-0.5.1@sha256:15dc2749e63177a848a1677e2f8f2ceef8355363acfed902adf5192d6beeb525 /data /srv/data
COPY --from=ghcr.io/mll-lab-nu/efe:vgc-files-0.5.1@sha256:15dc2749e63177a848a1677e2f8f2ceef8355363acfed902adf5192d6beeb525 /models /srv/models
COPY --from=ghcr.io/mll-lab-nu/efe:vgc-files-0.5.1@sha256:15dc2749e63177a848a1677e2f8f2ceef8355363acfed902adf5192d6beeb525 /teams /srv/teams
COPY --from=ghcr.io/mll-lab-nu/efe:opponent-files-0.1.0@sha256:52913bb95736faec0c23e90e4de77b7b6aafa334ffc94b557d63de47fb433ee1 /opponent.py /srv/opponent.py
COPY instance.json /srv/instance.json
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:vgc-files-0.5.1@sha256:15dc2749e63177a848a1677e2f8f2ceef8355363acfed902adf5192d6beeb525 /start.sh /srv/start.sh
CMD ["bash", "/srv/start.sh"]
