FROM game-exam-openra-rl:0fa2239e9bb41711adb1094eaf9c97ba72ee7cb6-exam-v3
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:openra-rl-files-0.4.4@sha256:b917562ace5362b6ab705265d994c5cdf51342daa8ad13d37be86ed93d556d13 /worker.py /offline.py /prepare_sdk.py /
RUN python -B /prepare_sdk.py
