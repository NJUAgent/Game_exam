FROM game-exam-openttd:866ac7696a138ee242891e9659b4bb49318902a2
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.1@sha256:8a8d9cede8ef2c9b238ffe96ba5c832726108ca24facfc89525e43d7c7003743 /server.py /opt/openttd/adapter.py
COPY --from=game-exam-common-tests:local /usr/local/lib/python3.12/site-packages/ /srv/media/
ENV PYTHONPATH=/opt/openttd:/opt/openttd/client:/srv/media
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.1@sha256:8a8d9cede8ef2c9b238ffe96ba5c832726108ca24facfc89525e43d7c7003743 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.1@sha256:8a8d9cede8ef2c9b238ffe96ba5c832726108ca24facfc89525e43d7c7003743 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.1@sha256:8a8d9cede8ef2c9b238ffe96ba5c832726108ca24facfc89525e43d7c7003743 /service.py /srv/service.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.1@sha256:8a8d9cede8ef2c9b238ffe96ba5c832726108ca24facfc89525e43d7c7003743 /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.1@sha256:8a8d9cede8ef2c9b238ffe96ba5c832726108ca24facfc89525e43d7c7003743 /server.py /srv/rail_native.py
COPY instance.json /srv/instance.json
RUN python -c 'import json; json.dump(json.load(open("/srv/instance.json"))["native"], open("/instance.json","w"))'
