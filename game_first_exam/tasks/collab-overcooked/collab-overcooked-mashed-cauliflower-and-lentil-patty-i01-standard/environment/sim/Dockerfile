FROM game-exam-collab-sim:d7ae1aa5e63d8ec076e96ee437fcbbd095278ef4-ebeba2950cce
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:collab-overcooked-files-0.5.3@sha256:68d7dc0dd00f47d7a5c38dc62e6668690cc17ecc5a76647fc8a7197bc4f8c4bd /adapter.py /instance_schema.py /role_channel.py /pixel_replay.py /kitchen_video.py /wire.py /offline.py /srv/
COPY instance.json /srv/instance.json
CMD ["python", "/srv/adapter.py"]
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/episode_evidence.py
