FROM docker.io/library/node:22.23.2-bookworm-slim@sha256:43aeff40f4afc22e83f7589a2f37e111cff5ca84529571f1c8415bcc5fcc21b2 AS sandbox
WORKDIR /deps
COPY --from=ghcr.io/mll-lab-nu/efe:untrusted-files-3.0.0@sha256:20f096fb2f11223ba77aa86944f77af0f2bac1a5bc48813fa3588f38b2f0ee5d /package.json /package-lock.json /deps/
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY --from=ghcr.io/mll-lab-nu/efe:untrusted-files-3.0.0@sha256:20f096fb2f11223ba77aa86944f77af0f2bac1a5bc48813fa3588f38b2f0ee5d /sandbox.js /deps/sandbox.js
RUN node_modules/.bin/esbuild sandbox.js --bundle --platform=browser --define:import.meta.url='"http://untrusted.invalid/sandbox.js"'  --loader:.wasm=binary --outfile=/out/sandbox.js

FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS assets
ADD --checksum=sha256:65a85aae3bd99e7ca4c918f2a6ca8989ffd82175257af65e809e02404138956f https://codeload.github.com/AlexNisnevich/untrusted/tar.gz/ab4a8ed28058a3f4b53cc48972b756ef9c97e862 /tmp/untrusted.tar.gz
WORKDIR /opt/untrusted
RUN tar -xzf /tmp/untrusted.tar.gz --strip-components=1 --wildcards \
    '*/README.md' '*/scripts/*.js' '*/lib/rotjs-library/rot.js' '*/lib/shortcut.js' \
    '*/lib/codemirror-3.1/lib/codemirror.js' '*/lib/codemirror-3.1/mode/javascript/javascript.js' \
    '*/levels/12_robotNav.jsx' '*/levels/13_robotMaze.jsx' '*/levels/14_crispsContest.jsx' \
    '*/levels/16_lasers.jsx' '*/levels/17_pointers.jsx' '*/levels/bonus/threeKeys.jsx' \
    '*/levels/bonus/labryinth.jsx' '*/levels/bonus/trapped.jsx' '*/levels/bonus/soccer.jsx'
ADD --checksum=sha256:0ba081f546084bd5097aa8a73c75931d5aa1fc4d6e846e53c21f98e6a1509988 https://code.jquery.com/jquery-1.10.2.min.js /opt/untrusted/jquery.js

FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 PLAYWRIGHT_BROWSERS_PATH=/opt/playwright
COPY --from=assets /opt/untrusted/ /opt/untrusted/
COPY --from=ghcr.io/mll-lab-nu/efe:untrusted-files-3.0.0@sha256:20f096fb2f11223ba77aa86944f77af0f2bac1a5bc48813fa3588f38b2f0ee5d /requirements.txt /srv/requirements.txt
RUN python3 -m pip install --no-cache-dir --only-binary=:all: --no-deps -r /srv/requirements.txt \
    && python3 -m pip check \
    && python3 -m playwright install --with-deps --only-shell chromium \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:untrusted-files-3.0.0@sha256:20f096fb2f11223ba77aa86944f77af0f2bac1a5bc48813fa3588f38b2f0ee5d /adapter.py /bridge.js /instance_schema.py /metric_rules.py /record-ffmpeg /srv/
COPY --from=sandbox /out/sandbox.js /srv/sandbox.js
COPY instance.json /srv/instance.json
ENV IMAGEIO_FFMPEG_EXE=/srv/record-ffmpeg
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
