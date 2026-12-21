FROM game-exam-openra-rl:0fa2239e9bb41711adb1094eaf9c97ba72ee7cb6-exam-v3
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:openra-rl-files-0.4.1@sha256:fd2cda38d357582a94eff75383fa8fa2acf0a04b93a3972b7f408938b5f0329a /worker.py /offline.py /prepare_sdk.py /
RUN python -B /prepare_sdk.py
