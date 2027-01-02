FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN pip install --no-cache-dir imageio==2.34.2 imageio-ffmpeg==0.5.1 pillow==10.4.0 numpy==1.26.4
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:factorio-files-0.8.0@sha256:63887d2a4c91ab044ada2ca8f46311490e20a3f7af46b4fade607bfcecb0c2e4 /adapter.py /instance_schema.py /metric_rules.py /fle_client.py /repl_source.py /factory_video.py /session_clock.py /srv/
COPY instance.json /srv/instance.json
RUN mkdir -p /evidence /data && chown 65534:65534 /evidence /data
USER 65534:65534
CMD ["python", "/srv/adapter.py"]
