FROM game-exam-collab-sim:d7ae1aa5e63d8ec076e96ee437fcbbd095278ef4-ebeba2950cce
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:collab-overcooked-files-0.5.0@sha256:d00f9b5d047219a72b276bcb996509f08ef79a4bb4b05ed296963eb44812fdb8 /adapter.py /instance_schema.py /role_channel.py /pixel_replay.py /kitchen_video.py /wire.py /offline.py /srv/
COPY instance.json /srv/instance.json
CMD ["python", "/srv/adapter.py"]
