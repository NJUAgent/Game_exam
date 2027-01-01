FROM game-exam-messenger:8b1b767e01cc23cb7b2cb6c184cde2d8c6b7b49a AS sdk
COPY --from=ghcr.io/mll-lab-nu/efe:messenger-files-0.4.3@sha256:7f31d1b5686bd0010a929e8981254e8bf9796b03792ebb5462c984436d3ab101 /public_sdk.py /public_sdk.py
RUN python /public_sdk.py

# Use a clean final stage so test assets do not appear in any image layer.
FROM python:3.10-slim@sha256:6ff506466f8b1e981719b468cc0023b8ef000b983cdec0eafe119d01f379e31d
COPY --from=sdk /usr/local /usr/local
COPY --from=sdk /vgdl /vgdl
COPY --from=sdk /public /sdk
ENV PYTHONPATH=/sdk:/vgdl SDL_VIDEODRIVER=dummy
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:messenger-files-0.4.3@sha256:7f31d1b5686bd0010a929e8981254e8bf9796b03792ebb5462c984436d3ab101 /worker.py /offline.py /
ENV CALLBACK_CPU=0.1
