FROM game-exam-catan:ee0632d7d03847f0f652c5723fba12b03115906e
ENTRYPOINT []
USER root
RUN python -m pip install --no-cache-dir --no-deps imageio==2.37.0 imageio-ffmpeg==0.6.0 pillow==11.3.0 numpy==1.26.4
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:catan-sdk-files-0.6.4@sha256:0ece1800e7b4e552a9c7aa442653b3284d1c6c0ed182711b67e098e49c18f6c4 /adapter.py /city_bot.py /program.py /instance_schema.py /metric_rules.py /match_evidence.py /service.py /collect.py /offline.py /evaluate.py /srv/
COPY instance.json /srv/instance.json
RUN mkdir -p /data /evidence /incoming
WORKDIR /srv
CMD ["python", "/srv/service.py"]
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/episode_evidence.py
