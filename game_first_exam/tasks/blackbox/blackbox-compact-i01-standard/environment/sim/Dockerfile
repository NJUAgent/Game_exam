FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy PYTHONPATH=/opt/rlp
COPY --from=ghcr.io/mll-lab-nu/efe:rlp-files-1.0.1@sha256:5ded228f76dbea5cb8f52406650dc55921d50c96a9d2b81334869fd3cce58834 /requirements.txt /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:rlp-files-1.0.1@sha256:5ded228f76dbea5cb8f52406650dc55921d50c96a9d2b81334869fd3cce58834 /install-native.sh /tmp/install-native.sh
ADD --checksum=sha256:3a308bf33f13b65a8cc11193d9eb04e10061bffe4b04ee8d50360efe1e2b84c6 https://codeload.github.com/ETH-DISCO/rlp/tar.gz/9116c7b19b492993449e0c55b579c71e0c818d23 /tmp/rlp.tar.gz
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev fonts-dejavu-core \
    && sh /tmp/install-native.sh /tmp/rlp.tar.gz /opt/rlp \
    && rm -rf /var/lib/apt/lists/* /tmp/rlp.tar.gz /tmp/install-native.sh
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:rlp-files-1.0.1@sha256:5ded228f76dbea5cb8f52406650dc55921d50c96a9d2b81334869fd3cce58834 /puzzle_adapter.py /srv/puzzle_adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:blackbox-files-2.0.0@sha256:2b372345a8c2a4a41afd7fc6b08727021e857a3abb86a172f663c19a999133d5 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:blackbox-files-2.0.0@sha256:2b372345a8c2a4a41afd7fc6b08727021e857a3abb86a172f663c19a999133d5 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
