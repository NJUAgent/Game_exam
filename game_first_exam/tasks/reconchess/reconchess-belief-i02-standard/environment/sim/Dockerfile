FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 STOCKFISH_EXECUTABLE=/usr/games/stockfish
RUN apt-get -o Acquire::Retries=2 update && apt-get install -y --no-install-recommends stockfish=15.1-4
COPY --from=ghcr.io/mll-lab-nu/efe:reconchess-files-0.6.1@sha256:3aa4dfaac146a4e830ebc40b094acfba2f2419a5761d6512aa9d725793a05d43 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --no-deps --require-hashes -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:reconchess-files-0.6.1@sha256:3aa4dfaac146a4e830ebc40b094acfba2f2419a5761d6512aa9d725793a05d43 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:reconchess-files-0.6.1@sha256:3aa4dfaac146a4e830ebc40b094acfba2f2419a5761d6512aa9d725793a05d43 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:reconchess-files-0.6.1@sha256:3aa4dfaac146a4e830ebc40b094acfba2f2419a5761d6512aa9d725793a05d43 /serve.py /srv/serve.py
COPY --from=ghcr.io/mll-lab-nu/efe:reconchess-files-0.6.1@sha256:3aa4dfaac146a4e830ebc40b094acfba2f2419a5761d6512aa9d725793a05d43 /opponents.py /srv/opponents.py
COPY instance.json /srv/instance.json
RUN mkdir -p /data && chown 10001 /data
USER 10001
WORKDIR /srv
CMD ["python3", "/srv/serve.py"]
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/episode_evidence.py
