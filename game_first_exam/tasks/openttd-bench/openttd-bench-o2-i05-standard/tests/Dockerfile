FROM game-exam-openttd:866ac7696a138ee242891e9659b4bb49318902a2
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.1@sha256:8a8d9cede8ef2c9b238ffe96ba5c832726108ca24facfc89525e43d7c7003743 /server.py /opt/openttd/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.1@sha256:8a8d9cede8ef2c9b238ffe96ba5c832726108ca24facfc89525e43d7c7003743 /render_video.py /tests/render_video.py
RUN python -m pip install --no-cache-dir imageio-ffmpeg==0.6.0 pillow==11.3.0
COPY test.sh /tests/test.sh
RUN chmod +x /tests/test.sh
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.1@sha256:8a8d9cede8ef2c9b238ffe96ba5c832726108ca24facfc89525e43d7c7003743 /replay.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /grade.py /tests/grade.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /tests/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /tests/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.1@sha256:8a8d9cede8ef2c9b238ffe96ba5c832726108ca24facfc89525e43d7c7003743 /instance_schema.py /tests/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.1@sha256:8a8d9cede8ef2c9b238ffe96ba5c832726108ca24facfc89525e43d7c7003743 /metric_rules.py /tests/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.1@sha256:8a8d9cede8ef2c9b238ffe96ba5c832726108ca24facfc89525e43d7c7003743 /verify.py /tests/verify.py
COPY instance.json /tests/instance.json
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
