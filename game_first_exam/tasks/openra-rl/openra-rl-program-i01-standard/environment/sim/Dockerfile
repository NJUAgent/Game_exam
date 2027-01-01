FROM game-exam-openra-rl:0fa2239e9bb41711adb1094eaf9c97ba72ee7cb6-exam-v3
ENTRYPOINT []
USER root
RUN python -m pip install --no-cache-dir --no-deps imageio==2.37.0 imageio-ffmpeg==0.6.0
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:openra-rl-files-0.5.0@sha256:c6f9a977285fb81333999c918b1ea004fc278c8a2a46bbc91aa100229571ce72 /adapter.py /program.py /instance_schema.py /metric_rules.py /match_evidence.py /service.py /collect.py /evaluate.py /srv/
COPY instance.json /srv/instance.json
RUN mkdir -p /data /evidence /incoming
WORKDIR /srv
CMD ["python", "/srv/service.py"]
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/episode_evidence.py
