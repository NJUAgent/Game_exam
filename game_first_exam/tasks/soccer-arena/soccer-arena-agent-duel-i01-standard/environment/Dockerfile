FROM docker.io/library/node:22.23.4-bookworm-slim@sha256:5ec23b7c622b00547753bc6ffd78085dd868a68aeb41c8e0a1418f033e13d96d AS node
FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules/ /usr/local/lib/node_modules/
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm && npm install -g @openai/codex@0.167.1 && npm cache clean --force
COPY --from=ghcr.io/mll-lab-nu/efe:soccer-arena-files-1.2.1@sha256:080f11b715578b5b4d7d9e6477f41681cc4c677bee5a712e5f4e647dc9552e32 /native/ /app/soccer/native/
COPY --from=ghcr.io/mll-lab-nu/efe:soccer-arena-files-1.2.1@sha256:080f11b715578b5b4d7d9e6477f41681cc4c677bee5a712e5f4e647dc9552e32 /package.json /adapter.js /play.js /live.js /app/soccer/
COPY --from=ghcr.io/mll-lab-nu/efe:soccer-arena-files-1.2.1@sha256:080f11b715578b5b4d7d9e6477f41681cc4c677bee5a712e5f4e647dc9552e32 /kit/ /app/soccer/kit/
RUN ln -s /app/soccer/kit/practice /usr/local/bin/practice && mkdir -p /app/output/submission
WORKDIR /app
