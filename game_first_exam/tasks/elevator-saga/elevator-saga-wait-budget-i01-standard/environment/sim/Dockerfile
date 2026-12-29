FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
ADD --checksum=sha256:d60acfe00a2932254bb0ad20e01b0d74397a0875595de719654b214f4b03f307 https://nodejs.org/dist/v22.23.2/node-v22.23.2-linux-x64.tar.xz /tmp/node.tar.xz
ADD --checksum=sha256:2c1519eb2f7baf03c8e08de469d75b579a792fa689ab47446ae81c0b4c4b58d9 https://codeload.github.com/magwo/elevatorsaga/tar.gz/e0c55bf8cf59243c32dc371b2cc7b2e3ec1664af /tmp/elevator-saga.tar.gz
RUN mkdir -p /srv/native && python3 -c 'import pathlib, tarfile; dst = pathlib.Path("/usr/local/bin/node"); dst.write_bytes(tarfile.open("/tmp/node.tar.xz").extractfile("node-v22.23.2-linux-x64/bin/node").read()); dst.chmod(0o755)'  \
    && tar -xzf /tmp/elevator-saga.tar.gz -C /srv/native --strip-components=1 \
    && rm /tmp/node.tar.xz /tmp/elevator-saga.tar.gz
COPY --from=ghcr.io/mll-lab-nu/efe:elevator-saga-files-3.0.0@sha256:0e24eb6a78c9087c7ba46bdef9b42803b4de0489fcffe49059e591e7dfe7d9c8 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --only-binary=:all: --no-deps -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:elevator-saga-files-3.0.0@sha256:0e24eb6a78c9087c7ba46bdef9b42803b4de0489fcffe49059e591e7dfe7d9c8 /adapter.py /instance_schema.py /metric_rules.py /engine.js /srv/
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
