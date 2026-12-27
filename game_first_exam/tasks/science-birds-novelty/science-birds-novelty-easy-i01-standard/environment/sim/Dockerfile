FROM game-exam-science-birds-novelty:1bc38e50-rgb-ws
USER root
ENTRYPOINT []
ENV PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
RUN command -v xvfb-run && command -v xauth
RUN python -m pip install --no-cache-dir --no-deps imageio==2.37.0 imageio-ffmpeg==0.6.0
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:science-birds-novelty-files-0.2.8@sha256:4baad1cc5d347ccfe622ec15db83dc3cd8da3f9243b394a22f163b0cd621eeda /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:science-birds-novelty-files-0.2.8@sha256:4baad1cc5d347ccfe622ec15db83dc3cd8da3f9243b394a22f163b0cd621eeda /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
RUN mkdir -p /data && chown sciencebirds /data
USER sciencebirds
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:live-replay-files-1.0.1@sha256:0ad20131fd9eb975bba03458b410628b059f174ed0e236b5456837d98cfc0973 /capture.py /serve.py /srv/
CMD ["python3", "/srv/serve.py"]
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/episode_evidence.py
