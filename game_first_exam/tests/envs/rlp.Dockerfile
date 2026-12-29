FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy PYTHONPATH=/opt/rlp
COPY game_first_exam/benchmarks/rlp/requirements.txt /requirements.txt
COPY game_first_exam/benchmarks/rlp/install-native.sh /tmp/install-native.sh
ADD --checksum=sha256:3a308bf33f13b65a8cc11193d9eb04e10061bffe4b04ee8d50360efe1e2b84c6 https://codeload.github.com/ETH-DISCO/rlp/tar.gz/9116c7b19b492993449e0c55b579c71e0c818d23 /tmp/rlp.tar.gz
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev fonts-dejavu-core \
    && sh /tmp/install-native.sh /tmp/rlp.tar.gz /opt/rlp \
    && rm -rf /var/lib/apt/lists/* /tmp/rlp.tar.gz /tmp/install-native.sh
RUN pip install --no-cache-dir --no-deps -r /requirements.txt && pip check
WORKDIR /repo
