FROM game-exam-catan:ee0632d7d03847f0f652c5723fba12b03115906e
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /grade.py /config_schema.py /reducers.py /tests/
RUN python -m pip install --no-cache-dir imageio-ffmpeg==0.6.0 pillow==11.3.0
COPY test.sh /tests/test.sh
RUN chmod +x /tests/test.sh
COPY --from=ghcr.io/mll-lab-nu/efe:catan-sdk-files-0.6.1@sha256:ac542cb02e77934367b1b00ffd4bf6e53c0a8b825bbddb532b0f3180edbda934 /replay.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:catan-sdk-files-0.6.1@sha256:ac542cb02e77934367b1b00ffd4bf6e53c0a8b825bbddb532b0f3180edbda934 /prepare_viewer.py /video.py /tests/
RUN (python3 -m pip install --no-cache-dir playwright==1.62.0 && python3 -m playwright install --with-deps --only-shell chromium \
    && python3 /tests/prepare_viewer.py) || echo "Optional native viewer unavailable" >&2
COPY --from=ghcr.io/mll-lab-nu/efe:catan-sdk-files-0.6.1@sha256:ac542cb02e77934367b1b00ffd4bf6e53c0a8b825bbddb532b0f3180edbda934 /instance_schema.py /metric_rules.py /match_evidence.py /verify.py /render_video.py /tests/
COPY instance.json /tests/instance.json
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
