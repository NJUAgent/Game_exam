FROM game-exam-collab-role:d7ae1aa5e63d8ec076e96ee437fcbbd095278ef4-ebeba2950cce
COPY --from=ghcr.io/mll-lab-nu/efe:collab-overcooked-files-0.5.3@sha256:68d7dc0dd00f47d7a5c38dc62e6668690cc17ecc5a76647fc8a7197bc4f8c4bd /similarity.py /wire.py /integration/
CMD ["python", "/integration/similarity.py"]
