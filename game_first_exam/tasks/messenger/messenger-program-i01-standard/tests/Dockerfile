FROM game-exam-messenger:8b1b767e01cc23cb7b2cb6c184cde2d8c6b7b49a
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /grade.py /config_schema.py /reducers.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:messenger-files-0.4.3@sha256:7f31d1b5686bd0010a929e8981254e8bf9796b03792ebb5462c984436d3ab101 /instance_schema.py /metric_rules.py /verify.py /program.py /render_video.py /tests/
COPY instance.json /tests/instance.json
RUN python -m pip install --no-cache-dir imageio-ffmpeg==0.6.0 pillow==11.3.0
COPY test.sh /tests/test.sh
RUN chmod +x /tests/test.sh
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /tests/episode_evidence.py
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.4-local@sha256:ef69a53559a4399dbb422aa936e824262743f505944a97e7732157c4c4555b7a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
