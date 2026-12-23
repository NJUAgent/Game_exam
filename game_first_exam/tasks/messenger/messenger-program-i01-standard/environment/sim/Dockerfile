FROM game-exam-messenger:8b1b767e01cc23cb7b2cb6c184cde2d8c6b7b49a
ENTRYPOINT []
USER root
RUN python -m pip install --no-cache-dir --no-deps imageio==2.37.0 imageio-ffmpeg==0.6.0
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:messenger-files-0.4.0@sha256:0f8f09ecbda9d098483f143ada1ca4b98965223b7e3bb06de3aeba60e65e01b9 /adapter.py /program.py /instance_schema.py /metric_rules.py /service.py /offline.py /evaluate.py /srv/
COPY instance.json /srv/instance.json
RUN mkdir -p /data /evidence
WORKDIR /srv
CMD ["python", "/srv/service.py"]
