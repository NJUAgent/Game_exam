FROM game-exam-omsim:7f2f447
USER root
ENTRYPOINT []
ENV PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
RUN python -m pip install --no-cache-dir --no-deps imageio==2.37.0 imageio-ffmpeg==0.6.0 numpy==1.26.4 Pillow==10.4.0
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:opus-magnum-files-0.4.4@sha256:5f426bd8cd8ff988d27c7bdd1d7d2438d0ad3a12d857304e61b2efac3b1347a8 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:opus-magnum-files-0.4.4@sha256:5f426bd8cd8ff988d27c7bdd1d7d2438d0ad3a12d857304e61b2efac3b1347a8 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:scoreboard-files-0.1.0@sha256:74b89dafda370bc7d9878f090a2733e19e2a22930481e09145674f70bb581214 /scoreboard.py /srv/scoreboard.py
COPY --from=game-exam-opus-magnum-data:a1f808199ba001a5 /opus-magnum-construction-i02-standard.puzzle /srv/input.puzzle
COPY --from=ghcr.io/mll-lab-nu/efe:opus-magnum-files-0.4.4@sha256:5f426bd8cd8ff988d27c7bdd1d7d2438d0ad3a12d857304e61b2efac3b1347a8 /serve.py /srv/serve.py
COPY instance.json /srv/instance.json
RUN mkdir -p /data && chown 10001 /data
USER 10001
WORKDIR /srv
CMD ["python3", "/srv/serve.py"]
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/episode_evidence.py
