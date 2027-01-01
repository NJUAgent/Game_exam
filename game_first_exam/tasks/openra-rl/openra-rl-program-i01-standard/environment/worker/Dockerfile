FROM game-exam-openra-rl:0fa2239e9bb41711adb1094eaf9c97ba72ee7cb6-exam-v3
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:openra-rl-files-0.5.0@sha256:c6f9a977285fb81333999c918b1ea004fc278c8a2a46bbc91aa100229571ce72 /worker.py /offline.py /prepare_sdk.py /
RUN python -B /prepare_sdk.py
