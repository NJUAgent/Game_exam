FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY test.sh instance.json /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /grade.py /tests/grade.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /reducers.py /tests/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /config_schema.py /tests/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:footsies-files-0.2.0@sha256:8626ad0f515c961bad210acc739b719eb71f26cc9bcaf09d191f22ac8ce6cba4 /instance_schema.py /tests/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:footsies-files-0.2.0@sha256:8626ad0f515c961bad210acc739b719eb71f26cc9bcaf09d191f22ac8ce6cba4 /metric_rules.py /tests/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:episode-files-1.0.0@sha256:21059a5b59c0760fe634047e695f69b1c1cb9457ba7586aec530ea498c1abed0 /verify_episode.py /tests/verify_episode.py
RUN chmod +x /tests/test.sh
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
