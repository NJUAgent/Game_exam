FROM game-tests:selenia-city
USER root
COPY test.sh /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /grade.py /tests/grade.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /tests/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /tests/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:selenia-city-files-0.5.0@sha256:67d418f166b2dea13ddae5f9b6cc2a87af03b4652c6f77dcaacfc8dcc51438a6 /instance_schema.py /tests/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:selenia-city-files-0.5.0@sha256:67d418f166b2dea13ddae5f9b6cc2a87af03b4652c6f77dcaacfc8dcc51438a6 /metric_rules.py /tests/metric_rules.py
RUN chmod +x /tests/test.sh
COPY --from=ghcr.io/mll-lab-nu/efe:selenia-city-files-0.5.0@sha256:67d418f166b2dea13ddae5f9b6cc2a87af03b4652c6f77dcaacfc8dcc51438a6 /replay.py /bridge/GameExamMain.java /viewer.js /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:selenia-city-files-0.5.0@sha256:67d418f166b2dea13ddae5f9b6cc2a87af03b4652c6f77dcaacfc8dcc51438a6 /prepare_viewer.py /tests/prepare.py
COPY --from=ghcr.io/mll-lab-nu/efe:viewer-files-0.2.0@sha256:2fe10c945eb3a731b1f5959816b7630fcba338999193fde71b363daf6f86e512 /video.py /tests/video.py
# Keep optional replay setup below the build budget and cache it across instances.
RUN timeout -k 10s 540s sh -ec 'python3 -m pip install --no-cache-dir playwright==1.62.0 && python3 -m playwright install --with-deps --only-shell chromium \
    && python3 /tests/prepare.py' || echo "Optional native viewer unavailable" >&2
COPY --from=ghcr.io/mll-lab-nu/efe:selenia-city-files-0.5.0@sha256:67d418f166b2dea13ddae5f9b6cc2a87af03b4652c6f77dcaacfc8dcc51438a6 /maps/C2-B.json /native/config/C2-B.json
COPY instance.json /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /tests/episode_evidence.py
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.4-local@sha256:ef69a53559a4399dbb422aa936e824262743f505944a97e7732157c4c4555b7a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
