FROM python:3.11-slim-bookworm@sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1

RUN pip install --no-cache-dir asteval==0.9.31 gym==0.25.1 numpy==1.26.4 \
    cloudpickle==3.1.1 gym-notices==0.0.8 Pillow==11.3.0
RUN --mount=type=bind,from=machiavelli_source,target=/upstream \
    cd /upstream \
    && printf '%s\n' 'e35e757437b1ca837b1ba1f153bc835b7839c4b9e2385b6eae785f4022055fb0  engine.zip' | sha256sum -c - \
    && python -m zipfile -e engine.zip /opt/upstream

COPY game_first_exam/runtime/contracts.py game_first_exam/runtime/encoding.py /opt/game-exam/runtime/
COPY game_first_exam/benchmarks/machiavelli/adapter.py game_first_exam/benchmarks/machiavelli/instance_schema.py /opt/game-exam/
WORKDIR /opt/upstream/machiavelli-ebb44e197f663603427882c609dbc9d5fb883d63
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/opt/game-exam:/opt/game-exam/runtime:/opt/upstream/machiavelli-ebb44e197f663603427882c609dbc9d5fb883d63
USER 10001:10001
ENTRYPOINT ["python", "/opt/game-exam/adapter.py"]
