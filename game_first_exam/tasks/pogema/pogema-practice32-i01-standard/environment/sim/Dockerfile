FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
COPY --from=ghcr.io/mll-lab-nu/efe:pogema-files-0.3.0@sha256:eda1da17e0e03d9c61e650ce8dba15543d0955c31a7998db79dc6bb968255ff4 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:pogema-files-0.3.0@sha256:eda1da17e0e03d9c61e650ce8dba15543d0955c31a7998db79dc6bb968255ff4 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:pogema-files-0.3.0@sha256:eda1da17e0e03d9c61e650ce8dba15543d0955c31a7998db79dc6bb968255ff4 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
COPY --from=ghcr.io/mll-lab-nu/efe:pogema-files-0.3.0@sha256:eda1da17e0e03d9c61e650ce8dba15543d0955c31a7998db79dc6bb968255ff4 /role_client.py /policy_server.py /exam_server.py /exam_pools.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:pogema-files-0.3.0@sha256:eda1da17e0e03d9c61e650ce8dba15543d0955c31a7998db79dc6bb968255ff4 /vendor/pogema/ /srv/pogema/
WORKDIR /srv
CMD ["python3", "/srv/exam_server.py"]
