FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN python -c "import urllib.request, hashlib, tarfile; p='/tmp/node.tar.xz'; urllib.request.urlretrieve('https://nodejs.org/dist/v24.22.2/node-v24.22.2-linux-x64.tar.xz',p); assert hashlib.file_digest(open(p,'rb'),'sha256').hexdigest() == '48cc0e21e048790e54c0cf5749c2725005313d652651c40b7a21feb9697aaf75'; tarfile.open(p).extractall('/opt',filter='data')" && rm /tmp/node.tar.xz
ENV PATH=/opt/node-v24.22.2-linux-x64/bin:$PATH
RUN pip install --no-cache-dir quickjs==1.19.4
COPY --from=ghcr.io/mll-lab-nu/efe:rts-arena-files-1.3.0@sha256:69ec50d5e8c4da407a55100fcfe63ea0f3c81100c253718f2b469ab86cce5a87 /native/ /tests/native/
COPY --from=ghcr.io/mll-lab-nu/efe:rts-arena-files-1.3.0@sha256:69ec50d5e8c4da407a55100fcfe63ea0f3c81100c253718f2b469ab86cce5a87 /adapter.py /engine.mjs /sandbox.py /grader.py /tournament.py /metric_rules.py /render.py /viewer.html /duel-ladder.json /tests/
COPY test.sh instance.json /tests/
RUN chmod +x /tests/test.sh
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
