FROM docker.io/library/python:3.9.25-slim-bookworm@sha256:03dee9ce00747bb5390e7b4ad00307b4dbc7790f7da77cc3581f93cfa99a6363 AS upstream
ADD --checksum=sha256:4b8cf47977306edde7f226b18027809668476778da47369f0bc9999a41b28e83 https://codeload.github.com/google-deepmind/meltingpot/tar.gz/700f646626c46b34292ae72b7007305afc85e8c0 /tmp/source.tar.gz
ADD --checksum=sha256:12b366231efa2f5f27876e823aaaa105d71a4febe6e1e1592a6b4c9ba4162b77 https://storage.googleapis.com/dm-meltingpot/meltingpot-assets-2.0.0.tar.gz /tmp/assets.tar.gz
RUN mkdir /upstream \
    && tar -xzf /tmp/source.tar.gz --strip-components=1 -C /upstream \
    && tar -xzf /tmp/assets.tar.gz -C /upstream/meltingpot --wildcards \
       'assets/saved_models/coop_mining/puppet_0/*'

FROM docker.io/library/python:3.9.25-slim-bookworm@sha256:03dee9ce00747bb5390e7b4ad00307b4dbc7790f7da77cc3581f93cfa99a6363
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 PYTHONPATH=/opt/meltingpot \
    CUDA_VISIBLE_DEVICES=-1 TF_ENABLE_ONEDNN_OPTS=0 TF_CPP_MIN_LOG_LEVEL=2 \
    TF_NUM_INTRAOP_THREADS=1 TF_NUM_INTEROP_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:coop-mining-files-2.0.0@sha256:adccb1fa6bbd26bdef3fc88dfaeda16bd6c88e01dc30153023f55a10cedee9e4 /meltingpot/requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --no-build-isolation --no-deps -r /srv/requirements.txt && pip check
COPY --from=upstream /upstream/meltingpot /opt/meltingpot/meltingpot
COPY --from=upstream /upstream/LICENSE /opt/meltingpot/LICENSE
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:coop-mining-files-2.0.0@sha256:adccb1fa6bbd26bdef3fc88dfaeda16bd6c88e01dc30153023f55a10cedee9e4 /coop-mining/adapter.py /coop-mining/instance_schema.py /srv/
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
