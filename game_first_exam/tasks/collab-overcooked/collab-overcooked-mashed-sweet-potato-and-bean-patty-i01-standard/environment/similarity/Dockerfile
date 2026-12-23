FROM game-exam-collab-role:d7ae1aa5e63d8ec076e96ee437fcbbd095278ef4-ebeba2950cce
COPY --from=ghcr.io/mll-lab-nu/efe:collab-overcooked-files-0.5.0@sha256:d00f9b5d047219a72b276bcb996509f08ef79a4bb4b05ed296963eb44812fdb8 /similarity.py /wire.py /integration/
CMD ["python", "/integration/similarity.py"]
