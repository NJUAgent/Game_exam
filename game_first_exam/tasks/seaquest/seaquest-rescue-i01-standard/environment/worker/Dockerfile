FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN pip install --no-cache-dir --only-binary=:all: numpy==2.2.6 pillow==11.3.0
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /game_client.py /app/game_client.py
COPY --from=ghcr.io/mll-lab-nu/efe:connection-files-0.1.0@sha256:6d1002dea6ca507b4148d3196e233838e645b33bcfa9a27ae4a43027ae519999 /service_connection.py /app/service_connection.py
COPY --from=ghcr.io/mll-lab-nu/efe:ale-files-0.8.0@sha256:8f280441f745b5cb7d22950a4419b9f04fac9eeee74dbea29a432da02117d6fd /ale/submit.py /ale/worker.py /app/
WORKDIR /app
CMD ["python3", "-B", "/app/worker.py"]
