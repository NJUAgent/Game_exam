FROM game-tests:selenia-city
USER root
COPY test.sh /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /grade.py /tests/grade.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /tests/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /tests/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:selenia-city-files-0.5.0@sha256:67d418f166b2dea13ddae5f9b6cc2a87af03b4652c6f77dcaacfc8dcc51438a6 /instance_schema.py /tests/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:selenia-city-files-0.5.0@sha256:67d418f166b2dea13ddae5f9b6cc2a87af03b4652c6f77dcaacfc8dcc51438a6 /metric_rules.py /tests/metric_rules.py
RUN chmod +x /tests/test.sh
COPY --from=ghcr.io/mll-lab-nu/efe:selenia-city-files-0.5.0@sha256:67d418f166b2dea13ddae5f9b6cc2a87af03b4652c6f77dcaacfc8dcc51438a6 /replay.py /bridge/GameExamMain.java /viewer.js /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:selenia-city-files-0.5.0@sha256:67d418f166b2dea13ddae5f9b6cc2a87af03b4652c6f77dcaacfc8dcc51438a6 /prepare_viewer.py /tests/prepare.py
COPY --from=ghcr.io/mll-lab-nu/efe:viewer-files-0.2.0@sha256:2fe10c945eb3a731b1f5959816b7630fcba338999193fde71b363daf6f86e512 /video.py /tests/video.py
# Keep optional replay setup below the build budget and cache it across instances.
RUN timeout -k 10s 540s sh -ec 'python3 -m pip install --no-cache-dir playwright==1.62.0 && python3 -m playwright install --with-deps --only-shell chromium \
    && python3 /tests/prepare.py' || echo "Optional native viewer unavailable" >&2
COPY --from=ghcr.io/mll-lab-nu/efe:selenia-city-files-0.5.0@sha256:67d418f166b2dea13ddae5f9b6cc2a87af03b4652c6f77dcaacfc8dcc51438a6 /maps/C3-E.json /native/config/C3-E.json
COPY instance.json /tests/
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
