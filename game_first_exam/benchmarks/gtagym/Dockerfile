FROM docker.io/library/node:22.22.2-bookworm@sha256:62e4daa6819762bbd3072af77cc282ab72c631c4aed30dd7980192babaf385b3
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates ffmpeg git python3 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/gtagym
RUN git init && git fetch --depth=1 https://github.com/ljbro/GTAGym.git 0d8f0fd7396caa4ccbbab9fe50ab382db717f773 \
    && git checkout --detach FETCH_HEAD
RUN npm ci && npx playwright install --with-deps chromium && npm run build
COPY adapter.py instance_schema.py /opt/game_exam/
CMD ["python3", "/opt/game_exam/adapter.py", "serve"]
