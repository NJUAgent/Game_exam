FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY --from=ghcr.io/mll-lab-nu/efe:pogema-files-0.3.0@sha256:eda1da17e0e03d9c61e650ce8dba15543d0955c31a7998db79dc6bb968255ff4 /worker-requirements.txt /opt/worker-requirements.txt
RUN pip install --no-cache-dir --no-deps -r /opt/worker-requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:pogema-files-0.3.0@sha256:eda1da17e0e03d9c61e650ce8dba15543d0955c31a7998db79dc6bb968255ff4 /worker.py /worker_entry.py /opt/
ENV PYTHONDONTWRITEBYTECODE=1 MONTY_TELEMETRY=0
RUN install -d -o 65534 -g 65534 -m 0755 /channel
USER 65534:65534
ENTRYPOINT ["python3","-I","/opt/worker_entry.py"]
