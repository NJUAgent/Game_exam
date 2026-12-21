FROM game-exam-catan:ee0632d7d03847f0f652c5723fba12b03115906e
ENTRYPOINT []
USER root
RUN python -m pip install --no-cache-dir --no-deps imageio==2.37.0 imageio-ffmpeg==0.6.0 pillow==11.3.0 numpy==1.26.4
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.6.0@sha256:bfb708928954d5cc194a614ab772a65b1e56f381b49dfeb2227c3d609e5f2ecc /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:catan-sdk-files-0.6.1@sha256:ac542cb02e77934367b1b00ffd4bf6e53c0a8b825bbddb532b0f3180edbda934 /adapter.py /city_bot.py /program.py /instance_schema.py /metric_rules.py /match_evidence.py /service.py /offline.py /evaluate.py /srv/
COPY instance.json /srv/instance.json
RUN mkdir -p /data /evidence
WORKDIR /srv
CMD ["python", "/srv/service.py"]
