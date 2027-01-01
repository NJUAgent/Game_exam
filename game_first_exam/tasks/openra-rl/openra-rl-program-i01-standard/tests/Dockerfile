FROM game-exam-openra-rl:0fa2239e9bb41711adb1094eaf9c97ba72ee7cb6-exam-v3
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /grade.py /config_schema.py /reducers.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:openra-rl-files-0.5.1@sha256:46f13091d9bbd972ef381236d10bc3c62741d001c105fe74d0a61ade4dabbaa6 /instance_schema.py /metric_rules.py /match_evidence.py /verify.py /program.py /render_video.py /tests/
COPY instance.json /tests/instance.json
RUN python -m pip install --no-cache-dir imageio-ffmpeg==0.6.0 pillow==11.3.0
COPY test.sh /tests/test.sh
RUN chmod +x /tests/test.sh
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /tests/episode_evidence.py
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.4-local@sha256:ef69a53559a4399dbb422aa936e824262743f505944a97e7732157c4c4555b7a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
