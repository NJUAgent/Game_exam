FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY test.sh /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /grade.py /tests/grade.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /tests/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /tests/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:screeps-files-0.6.1@sha256:cf1799d7acca78c3b0cc74e5e1957c5798c568764c35ce7fd5d349c38040ba3d /instance_schema.py /tests/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:screeps-files-0.6.1@sha256:cf1799d7acca78c3b0cc74e5e1957c5798c568764c35ce7fd5d349c38040ba3d /metric_rules.py /tests/metric_rules.py
RUN chmod +x /tests/test.sh
COPY --from=ghcr.io/mll-lab-nu/efe:screeps-files-0.6.1@sha256:cf1799d7acca78c3b0cc74e5e1957c5798c568764c35ce7fd5d349c38040ba3d /replay.py /viewer.js /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:screeps-files-0.6.1@sha256:cf1799d7acca78c3b0cc74e5e1957c5798c568764c35ce7fd5d349c38040ba3d /prepare_viewer.py /tests/prepare.py
COPY --from=ghcr.io/mll-lab-nu/efe:viewer-files-0.2.0@sha256:2fe10c945eb3a731b1f5959816b7630fcba338999193fde71b363daf6f86e512 /video.py /tests/video.py
# Keep optional replay setup below the build budget and cache it across instances.
RUN timeout -k 10s 540s sh -ec 'python3 -m pip install --no-cache-dir playwright==1.62.0 imageio-ffmpeg==0.6.0 && python3 -m playwright install --with-deps --only-shell chromium \
    && python3 /tests/prepare.py' || echo "Optional native viewer unavailable" >&2
COPY instance.json /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /tests/episode_evidence.py
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.4-local@sha256:ef69a53559a4399dbb422aa936e824262743f505944a97e7732157c4c4555b7a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
