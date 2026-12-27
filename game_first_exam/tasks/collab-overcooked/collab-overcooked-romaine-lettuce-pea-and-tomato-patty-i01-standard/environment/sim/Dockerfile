FROM game-exam-collab-sim:d7ae1aa5e63d8ec076e96ee437fcbbd095278ef4-ebeba2950cce
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:collab-overcooked-files-0.5.1@sha256:b15f7575c81cfde20fa91b42c0fe762dc49e78fb9ee9b21bef1a893a597bfe71 /adapter.py /instance_schema.py /role_channel.py /pixel_replay.py /kitchen_video.py /wire.py /offline.py /srv/
COPY instance.json /srv/instance.json
CMD ["python", "/srv/adapter.py"]
