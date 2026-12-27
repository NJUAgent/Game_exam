# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:inklinetown-files-0.2.1@sha256:08a7e979ebf0d5a3ef34cf2377f26b1842c399c27ddf0d6e403f8a296c95afb2 /requirements.txt /srv/requirements.txt
RUN pip install --timeout 90 --no-cache-dir -r /srv/requirements.txt
COPY --from=docker.io/library/node:24-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 /usr/local/bin/node /usr/local/bin/node
COPY --from=ghcr.io/mll-lab-nu/efe:inklinetown-files-0.2.1@sha256:08a7e979ebf0d5a3ef34cf2377f26b1842c399c27ddf0d6e403f8a296c95afb2 /runtime_files.py /srv/runtime_files.py
RUN python /srv/runtime_files.py /opt/inklinetown
COPY --from=ghcr.io/mll-lab-nu/efe:inklinetown-files-0.2.1@sha256:08a7e979ebf0d5a3ef34cf2377f26b1842c399c27ddf0d6e403f8a296c95afb2 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:inklinetown-files-0.2.1@sha256:08a7e979ebf0d5a3ef34cf2377f26b1842c399c27ddf0d6e403f8a296c95afb2 /commands.py /srv/commands.py
COPY --from=ghcr.io/mll-lab-nu/efe:inklinetown-files-0.2.1@sha256:08a7e979ebf0d5a3ef34cf2377f26b1842c399c27ddf0d6e403f8a296c95afb2 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:inklinetown-files-0.2.1@sha256:08a7e979ebf0d5a3ef34cf2377f26b1842c399c27ddf0d6e403f8a296c95afb2 /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:inklinetown-files-0.2.1@sha256:08a7e979ebf0d5a3ef34cf2377f26b1842c399c27ddf0d6e403f8a296c95afb2 /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:inklinetown-files-0.2.1@sha256:08a7e979ebf0d5a3ef34cf2377f26b1842c399c27ddf0d6e403f8a296c95afb2 /town.mjs /srv/town.mjs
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
