FROM game-exam-messenger:8b1b767e01cc23cb7b2cb6c184cde2d8c6b7b49a
ENTRYPOINT []
USER root
RUN python -m pip install --no-cache-dir --no-deps imageio==2.37.0 imageio-ffmpeg==0.6.0
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:messenger-files-0.4.3@sha256:7f31d1b5686bd0010a929e8981254e8bf9796b03792ebb5462c984436d3ab101 /adapter.py /program.py /instance_schema.py /metric_rules.py /service.py /collect.py /offline.py /evaluate.py /srv/
COPY instance.json /srv/instance.json
RUN mkdir -p /data /evidence /incoming
WORKDIR /srv
CMD ["python", "/srv/service.py"]
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/episode_evidence.py
