FROM game-exam-local:little-alchemy2-assets-d6a685c
USER root
ENTRYPOINT []
ENV PYTHONUNBUFFERED=1 OMP_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:little-alchemy2-files-0.4.1@sha256:b55c7903ec0be3861a6f8a0f65e30b3d97b9bad73dc248714cd35cffc8b6c0c5 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:little-alchemy2-files-0.4.1@sha256:b55c7903ec0be3861a6f8a0f65e30b3d97b9bad73dc248714cd35cffc8b6c0c5 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:scoreboard-files-0.1.0@sha256:74b89dafda370bc7d9878f090a2733e19e2a22930481e09145674f70bb581214 /scoreboard.py /srv/scoreboard.py
COPY instance.json /srv/instance.json
# Fail the build on an incompatible local release. The adapter rechecks at every boot.
RUN cd /srv && python3 -c 'import json, pathlib, adapter; p=pathlib.Path("."); adapter.load_game(p, json.loads((p/"instance.json").read_bytes())["release"]["asset_sha256"])'
RUN mkdir -p /data && chown 10001 /data
USER 10001
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:live-replay-files-1.0.1@sha256:0ad20131fd9eb975bba03458b410628b059f174ed0e236b5456837d98cfc0973 /capture.py /serve.py /srv/
CMD ["python3", "/srv/serve.py"]
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/episode_evidence.py
