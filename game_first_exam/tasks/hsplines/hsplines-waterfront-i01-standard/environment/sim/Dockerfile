FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
COPY --from=ghcr.io/mll-lab-nu/efe:hsplines-files-1.2.0@sha256:1ec7b7ed371122991c802be9631f68f7670896b7d6b6193c8dc7c775963325cf /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:hsplines-files-1.2.0@sha256:1ec7b7ed371122991c802be9631f68f7670896b7d6b6193c8dc7c775963325cf /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:hsplines-files-1.2.0@sha256:1ec7b7ed371122991c802be9631f68f7670896b7d6b6193c8dc7c775963325cf /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:hsplines-files-1.2.0@sha256:1ec7b7ed371122991c802be9631f68f7670896b7d6b6193c8dc7c775963325cf /build_engine.py /srv/build_engine.py
COPY --from=ghcr.io/mll-lab-nu/efe:hsplines-files-1.2.0@sha256:1ec7b7ed371122991c802be9631f68f7670896b7d6b6193c8dc7c775963325cf /bridge.ts /srv/bridge.ts
RUN python3 /srv/build_engine.py /opt/hsplines
COPY --from=ghcr.io/mll-lab-nu/efe:hsplines-files-1.2.0@sha256:1ec7b7ed371122991c802be9631f68f7670896b7d6b6193c8dc7c775963325cf /demo_fonts.py /srv/demo_fonts.py
RUN python3 /srv/demo_fonts.py
COPY --from=ghcr.io/mll-lab-nu/efe:hsplines-files-1.2.0@sha256:1ec7b7ed371122991c802be9631f68f7670896b7d6b6193c8dc7c775963325cf /demo.py /srv/demo.py
COPY --from=ghcr.io/mll-lab-nu/efe:hsplines-files-1.2.0@sha256:1ec7b7ed371122991c802be9631f68f7670896b7d6b6193c8dc7c775963325cf /demo_view.py /srv/demo_view.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
