# check=skip=InvalidBaseImagePlatform
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:balatro-files-0.7.1@sha256:fd7099279d1fbc3f341f9cd7add255b72d49a7bda775c7251a8d6f0d38f892a6 /requirements.txt /srv/requirements.txt
ENV PYTHONHASHSEED=0 SDL_VIDEODRIVER=dummy OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates build-essential git cmake perl zlib1g-dev && rm -rf /var/lib/apt/lists/*
RUN git clone https://github.com/RealMyth21/balatro-bot.git /opt/bot && cd /opt/bot && git checkout 98ade1a1ceb92934cea5b9c8e7de6df0ed885e0c && python scripts/setup.py balatrobot && test "$(git -C vendor/balatrobot rev-parse HEAD)" = 9052d76f14723293f6c6b2cecaa791a5c4ae68f3 && python scripts/setup.py luajit
ENV PYTHONPATH=/opt/bot BALATRO_SRC=/opt/game ENGINE_UNLOCK_ALL=1
RUN pip install --no-cache-dir -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:balatro-files-0.7.1@sha256:fd7099279d1fbc3f341f9cd7add255b72d49a7bda775c7251a8d6f0d38f892a6 /spectator.py /srv/spectator.py
COPY --from=ghcr.io/mll-lab-nu/efe:balatro-files-0.7.1@sha256:fd7099279d1fbc3f341f9cd7add255b72d49a7bda775c7251a8d6f0d38f892a6 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:balatro-files-0.7.1@sha256:fd7099279d1fbc3f341f9cd7add255b72d49a7bda775c7251a8d6f0d38f892a6 /campaign.py /srv/campaign.py
COPY --from=ghcr.io/mll-lab-nu/efe:balatro-files-0.7.1@sha256:fd7099279d1fbc3f341f9cd7add255b72d49a7bda775c7251a8d6f0d38f892a6 /instance_schema.py /srv/instance_schema.py
COPY --from=localhost/game-exam-assets/balatro:v1@sha256:fb7878fc74ba823cfd2b72bfa5b79eb393c9dd5b0de7242d53cfb45be4ec0032 / /opt/game/
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
