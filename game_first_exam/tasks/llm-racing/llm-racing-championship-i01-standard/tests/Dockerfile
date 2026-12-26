FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN python -c "import urllib.request, hashlib, tarfile; p='/tmp/node.tar.xz'; urllib.request.urlretrieve('https://nodejs.org/dist/v22.23.4/node-v22.23.4-linux-x64.tar.xz',p); assert hashlib.file_digest(open(p,'rb'),'sha256').hexdigest() == '1805bcd35e6815559bd2eb97db438d3fdb0eb3a5e6a977b7c1badca76337e9ce'; tarfile.open(p).extractall('/opt',filter='data')" && rm /tmp/node.tar.xz
ENV PATH=/opt/node-v22.23.4-linux-x64/bin:$PATH
RUN pip install --no-cache-dir Pillow==11.3.0 imageio-ffmpeg==0.6.0
COPY --from=ghcr.io/mll-lab-nu/efe:llm-racing-files-1.1.0@sha256:8c856c40945a91f529366133967c044e1d43f2133ed05ad42f3e189a0ce4f920 /package.json /package-lock.json /srv/racing/
WORKDIR /srv/racing
RUN npm ci --no-audit --no-fund
COPY --from=ghcr.io/mll-lab-nu/efe:llm-racing-files-1.1.0@sha256:8c856c40945a91f529366133967c044e1d43f2133ed05ad42f3e189a0ce4f920 /native/ /srv/racing/native/
RUN node native/build.cjs
COPY --from=ghcr.io/mll-lab-nu/efe:llm-racing-files-1.1.0@sha256:8c856c40945a91f529366133967c044e1d43f2133ed05ad42f3e189a0ce4f920 /tracks/monaco.json /tracks/silverstone.json /tracks/portimao.json /tracks/barcelona.json /tracks/spa.json /tracks/proto-ring.json /srv/racing/tracks/
COPY --from=ghcr.io/mll-lab-nu/efe:llm-racing-files-1.1.0@sha256:8c856c40945a91f529366133967c044e1d43f2133ed05ad42f3e189a0ce4f920 /kit/baseline-driver.js /srv/racing/kit/baseline-driver.js
COPY --from=ghcr.io/mll-lab-nu/efe:llm-racing-files-1.1.0@sha256:8c856c40945a91f529366133967c044e1d43f2133ed05ad42f3e189a0ce4f920 /SOURCE.json /tests/SOURCE.json
COPY --from=ghcr.io/mll-lab-nu/efe:llm-racing-files-1.1.0@sha256:8c856c40945a91f529366133967c044e1d43f2133ed05ad42f3e189a0ce4f920 /adapter.py /metric_rules.py /grader.py /render.py /instance_schema.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /reducers.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-submission-files-0.1.2@sha256:ed417c322a56eca60d7b6d627574e8262aca55320dd26053ab6f484d0a6fb246 /submission_config.py /tests/
COPY test.sh instance.json /tests/
RUN chmod +x /tests/test.sh
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
