FROM game-exam-openra-rl:0fa2239e9bb41711adb1094eaf9c97ba72ee7cb6-exam-v3
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:openra-rl-files-0.5.1@sha256:46f13091d9bbd972ef381236d10bc3c62741d001c105fe74d0a61ade4dabbaa6 /worker.py /offline.py /prepare_sdk.py /
RUN python -B /prepare_sdk.py
