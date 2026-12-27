FROM game-exam-collab-role:d7ae1aa5e63d8ec076e96ee437fcbbd095278ef4-ebeba2950cce
COPY --from=ghcr.io/mll-lab-nu/efe:collab-overcooked-files-0.5.1@sha256:b15f7575c81cfde20fa91b42c0fe762dc49e78fb9ee9b21bef1a893a597bfe71 /similarity.py /wire.py /integration/
CMD ["python", "/integration/similarity.py"]
