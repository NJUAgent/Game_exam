FROM game-exam-catan:ee0632d7d03847f0f652c5723fba12b03115906e
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /grade.py /config_schema.py /reducers.py /tests/
RUN python -m pip install --no-cache-dir imageio-ffmpeg==0.6.0 pillow==11.3.0
COPY test.sh /tests/test.sh
RUN chmod +x /tests/test.sh
COPY --from=ghcr.io/mll-lab-nu/efe:catan-sdk-files-0.6.4@sha256:0ece1800e7b4e552a9c7aa442653b3284d1c6c0ed182711b67e098e49c18f6c4 /replay.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:catan-sdk-files-0.6.4@sha256:0ece1800e7b4e552a9c7aa442653b3284d1c6c0ed182711b67e098e49c18f6c4 /prepare_viewer.py /video.py /tests/
RUN (python3 -m pip install --no-cache-dir playwright==1.62.0 && python3 -m playwright install --with-deps --only-shell chromium \
    && python3 /tests/prepare_viewer.py) || echo "Optional native viewer unavailable" >&2
COPY --from=ghcr.io/mll-lab-nu/efe:catan-sdk-files-0.6.4@sha256:0ece1800e7b4e552a9c7aa442653b3284d1c6c0ed182711b67e098e49c18f6c4 /instance_schema.py /metric_rules.py /match_evidence.py /verify.py /render_video.py /tests/
COPY instance.json /tests/instance.json
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /tests/episode_evidence.py
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.4-local@sha256:ef69a53559a4399dbb422aa936e824262743f505944a97e7732157c4c4555b7a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
