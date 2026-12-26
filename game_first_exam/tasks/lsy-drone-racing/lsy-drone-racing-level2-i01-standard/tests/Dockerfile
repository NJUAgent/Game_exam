FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:97983fa8cc88343512862c62307159a82261c3528dc025f79e5a3f7af43e50b4
ENV JAX_PLATFORMS=cpu JAX_COMPILATION_CACHE_DIR=/tmp/jaxcache OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY --from=ghcr.io/mll-lab-nu/efe:lsy-drone-racing-files-1.1.1@sha256:1578047500ec36753ef7ba0a02210ad437d742b7834e833394282abeaa7c7744 /requirements.txt /requirements.txt
RUN --mount=type=cache,id=lsy-cp312,target=/wheels \
    (pip install --no-index --no-compile --find-links=/wheels --require-hashes --no-deps -r /requirements.txt || \
     pip install --no-compile --only-binary=:all: --require-hashes --no-deps -r /requirements.txt) && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:lsy-drone-racing-files-1.1.1@sha256:1578047500ec36753ef7ba0a02210ad437d742b7834e833394282abeaa7c7744 /public/ /usr/local/lib/python3.12/site-packages/
RUN mkdir -p /opt/runner/entry /opt/runner/usr/local/lib/python3.12/site-packages /opt/runner/lib && \
    cp -a /lib/x86_64-linux-gnu /opt/runner/lib/ && \
    cp -a /usr/local/lib/libpython* /opt/runner/usr/local/lib/ && \
    cd /usr/local/lib/python3.12 && \
    for f in *; do if [ "$f" != site-packages ]; then cp -a "$f" /opt/runner/usr/local/lib/python3.12/; fi; done && \
    cd site-packages && cp -a numpy numpy.libs scipy scipy.libs lsy_drone_racing /opt/runner/usr/local/lib/python3.12/site-packages/
COPY --from=ghcr.io/mll-lab-nu/efe:lsy-drone-racing-files-1.1.1@sha256:1578047500ec36753ef7ba0a02210ad437d742b7834e833394282abeaa7c7744 /native/ /tests/native/
COPY --from=ghcr.io/mll-lab-nu/efe:lsy-drone-racing-files-1.1.1@sha256:1578047500ec36753ef7ba0a02210ad437d742b7834e833394282abeaa7c7744 /adapter.py /grader.py /level0.toml /level2.toml /worker.py /metric_rules.py /replay.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /recording.py /tests/
COPY test.sh instance.json /tests/
RUN chmod +x /tests/test.sh
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
