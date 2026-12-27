FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS source
ADD --checksum=sha256:b718ff972661faede527b066137784b2ac5a1b2d239b839b488d6b5718ffdf45 https://codeload.github.com/Analogy-AI/fm-bench/tar.gz/47eb43922af60eebf080336ec60b029164c79e17 /tmp/upstream.tar.gz
RUN mkdir /src && tar -xzf /tmp/upstream.tar.gz -C /src --strip-components=1

FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS native
COPY --from=source /src/engine /opt/fm-bench/engine
COPY --from=source /src/score /opt/fm-bench/score
COPY --from=source /src/params.yaml /opt/fm-bench/params.yaml
COPY --from=source /src/rules.md /opt/fm-bench/rules.md
COPY --from=source /src/LICENSE /opt/fm-bench/LICENSE
COPY --from=source /src/NOTICE /opt/fm-bench/NOTICE
ENV PYTHONPATH=/opt/fm-bench
RUN pip install --no-cache-dir --no-deps numpy==1.26.4 pillow==10.4.0 imageio==2.37.0 imageio-ffmpeg==0.6.0 PyYAML==6.0.3 && pip check
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /repo

FROM native
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:fm-bench-files-0.2.1@sha256:1cba51e888a7c135d83aad372cdba32074785c1946cb5f2021f9e999408ebf22 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:fm-bench-files-0.2.1@sha256:1cba51e888a7c135d83aad372cdba32074785c1946cb5f2021f9e999408ebf22 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/episode_evidence.py
