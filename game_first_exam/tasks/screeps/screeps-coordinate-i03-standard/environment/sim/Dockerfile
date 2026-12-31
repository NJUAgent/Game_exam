FROM game-tests:screeps
USER root
# The native storage process resolves localhost independently of its IPv4 client.
RUN echo "precedence ::ffff:127.0.0.1/128 100" >> /etc/gai.conf
ENTRYPOINT []
ENV PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:screeps-files-0.6.1@sha256:cf1799d7acca78c3b0cc74e5e1957c5798c568764c35ce7fd5d349c38040ba3d /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:screeps-files-0.6.1@sha256:cf1799d7acca78c3b0cc74e5e1957c5798c568764c35ce7fd5d349c38040ba3d /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:screeps-files-0.6.1@sha256:cf1799d7acca78c3b0cc74e5e1957c5798c568764c35ce7fd5d349c38040ba3d /engine.cjs /srv/engine.cjs
COPY --from=ghcr.io/mll-lab-nu/efe:screeps-files-0.6.1@sha256:cf1799d7acca78c3b0cc74e5e1957c5798c568764c35ce7fd5d349c38040ba3d /team.js /srv/team.js
COPY instance.json /srv/instance.json
RUN mkdir -p /data && chown 10001 /data
ENV SCREEPS_ROOM_LOG=/data/room.jsonl
USER 10001
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:live-replay-files-1.0.1@sha256:0ad20131fd9eb975bba03458b410628b059f174ed0e236b5456837d98cfc0973 /capture.py /serve.py /srv/
CMD ["python3", "/srv/serve.py"]
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/episode_evidence.py
