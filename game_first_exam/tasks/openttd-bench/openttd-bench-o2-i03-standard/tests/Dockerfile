FROM game-exam-openttd:866ac7696a138ee242891e9659b4bb49318902a2
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.2@sha256:4f9bdb16e7f6450a525df04e4117df9ccf156b84186f652ab4929e27130b8913 /server.py /opt/openttd/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.2@sha256:4f9bdb16e7f6450a525df04e4117df9ccf156b84186f652ab4929e27130b8913 /render_video.py /tests/render_video.py
RUN python -m pip install --no-cache-dir imageio-ffmpeg==0.6.0 pillow==11.3.0
COPY test.sh /tests/test.sh
RUN chmod +x /tests/test.sh
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.2@sha256:4f9bdb16e7f6450a525df04e4117df9ccf156b84186f652ab4929e27130b8913 /replay.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /grade.py /tests/grade.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /tests/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /tests/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.2@sha256:4f9bdb16e7f6450a525df04e4117df9ccf156b84186f652ab4929e27130b8913 /instance_schema.py /tests/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.2@sha256:4f9bdb16e7f6450a525df04e4117df9ccf156b84186f652ab4929e27130b8913 /metric_rules.py /tests/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.2@sha256:4f9bdb16e7f6450a525df04e4117df9ccf156b84186f652ab4929e27130b8913 /verify.py /tests/verify.py
COPY instance.json /tests/instance.json
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /tests/episode_evidence.py
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
