FROM docker.io/library/node:22.23.4-bookworm-slim@sha256:5ec23b7c622b00547753bc6ffd78085dd868a68aeb41c8e0a1418f033e13d96d
WORKDIR /brain
COPY package.json brain_process.js ./
COPY native/server/arena/brainbox.js native/server/arena/sandbox.js native/server/arena/validate_worker.js native/server/arena/
COPY native/shared/ native/shared/
USER 65534:65534
ENTRYPOINT ["node", "--max-old-space-size=64", "/brain/brain_process.js"]
