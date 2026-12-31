FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates build-essential libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:footsies-files-0.2.0@sha256:8626ad0f515c961bad210acc739b719eb71f26cc9bcaf09d191f22ac8ce6cba4 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt \
     && python3 -c "import imageio, imageio_ffmpeg, footsiesgym; imageio_ffmpeg.get_ffmpeg_version(); env = footsiesgym.make(backend='c', device='cpu', headless=True, return_fight_state_in_infos=True); env.reset(); env.close()"
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:footsies-files-0.2.0@sha256:8626ad0f515c961bad210acc739b719eb71f26cc9bcaf09d191f22ac8ce6cba4 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:footsies-files-0.2.0@sha256:8626ad0f515c961bad210acc739b719eb71f26cc9bcaf09d191f22ac8ce6cba4 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
