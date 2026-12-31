FROM game-exam-collab-role:d7ae1aa5e63d8ec076e96ee437fcbbd095278ef4-ebeba2950cce
COPY --from=ghcr.io/mll-lab-nu/efe:collab-overcooked-files-0.5.4@sha256:2b77a32cde45af5020ffedfd5d6c3833f45cda8e2819084b58313dfe77d0ab40 /similarity.py /wire.py /integration/
CMD ["python", "/integration/similarity.py"]
