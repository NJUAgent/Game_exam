FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
WORKDIR /srv
RUN apt-get update && apt-get install -y --no-install-recommends libstdc++6 fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/mll-lab-nu/efe:sapai-files-0.2.0@sha256:481db426126e293958d210c288577cd2b494cb9a169946cff77e61174de02af5 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --no-deps --retries 5 --timeout 120 -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:sapai-files-0.2.0@sha256:481db426126e293958d210c288577cd2b494cb9a169946cff77e61174de02af5 /install_engine.py /srv/install_engine.py
ENV PYTHONWARNINGS=ignore::FutureWarning:sklearn.preprocessing._encoders
ENV PYTHONPATH=/srv/sapai:/srv/sapai-gym
RUN python3 /srv/install_engine.py && python3 -c "import sapai_gym, imageio, imageio_ffmpeg"
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:sapai-files-0.2.0@sha256:481db426126e293958d210c288577cd2b494cb9a169946cff77e61174de02af5 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:sapai-files-0.2.0@sha256:481db426126e293958d210c288577cd2b494cb9a169946cff77e61174de02af5 /instance_schema.py /srv/instance_schema.py
COPY instance.json /srv/instance.json
ENV SAPAI_DIR=/srv/sapai
ENV SAPAI_COMMIT_FILE=/srv/sapai_commit.txt
CMD ["python3", "/srv/server.py"]
