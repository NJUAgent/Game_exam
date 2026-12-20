FROM game-exam-messenger:8b1b767e01cc23cb7b2cb6c184cde2d8c6b7b49a
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /grade.py /config_schema.py /reducers.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:messenger-files-0.4.0@sha256:0f8f09ecbda9d098483f143ada1ca4b98965223b7e3bb06de3aeba60e65e01b9 /instance_schema.py /metric_rules.py /verify.py /program.py /render_video.py /tests/
COPY instance.json /tests/instance.json
RUN python -m pip install --no-cache-dir imageio-ffmpeg==0.6.0 pillow==11.3.0
COPY test.sh /tests/test.sh
RUN chmod +x /tests/test.sh
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
