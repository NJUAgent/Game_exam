FROM docker.io/library/node:24.24.0-bookworm-slim@sha256:115c0283a4266dd3efe6c0cd3841738842d8fd66fb8b4fd2eebbaee2ff7d27b8 AS native
ADD --checksum=sha256:a768b526635cf9e8c4bc84a1b1b8359404ae5bec33aafa0854a63edd449d7bc4 https://codeload.github.com/gvtulder/tessel/tar.gz/c72b1f879a1861ce427b369f9bcffc69c091f137 /tmp/tessel.tar.gz
WORKDIR /tessel
RUN tar -xzf /tmp/tessel.tar.gz --strip-components=1 --wildcards '*/src/*' '*/package.json' '*/package-lock.json' '*/LICENSE.md' \
    && npm ci --ignore-scripts --no-audit --no-fund
COPY --from=ghcr.io/mll-lab-nu/efe:tessel-files-1.4.0@sha256:e9a72d825b491c9348e40425731a5444f4d43f465afa801ef64d4e34b2ede264 /bridge.ts /native.ts /messages.ts /viewer.ts /tessel/
RUN node_modules/.bin/esbuild bridge.ts --bundle --platform=node --format=esm --alias:@lingui/core/macro=./messages.ts --outfile=/out/bridge.mjs \
    && node_modules/.bin/esbuild viewer.ts --bundle --platform=browser --alias:@lingui/core/macro=./messages.ts --minify --outfile=/out/viewer.js \
    && cp LICENSE.md /out/
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY test.sh instance.json /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /grade.py /tests/grade.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /tests/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /tests/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:tessel-files-1.4.0@sha256:e9a72d825b491c9348e40425731a5444f4d43f465afa801ef64d4e34b2ede264 /instance_schema.py /tests/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:tessel-files-1.4.0@sha256:e9a72d825b491c9348e40425731a5444f4d43f465afa801ef64d4e34b2ede264 /metric_rules.py /tests/metric_rules.py
RUN chmod +x /tests/test.sh
COPY --from=native /usr/local/bin/node /usr/local/bin/node
COPY --from=native /out/bridge.mjs /srv/native/bridge.mjs
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
