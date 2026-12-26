FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
COPY game_first_exam/tests/envs/locks/hsplines.txt /requirements.txt
RUN pip install --no-cache-dir --no-deps -r /requirements.txt
RUN pip check
WORKDIR /repo
COPY game_first_exam/benchmarks/hsplines/build_engine.py game_first_exam/benchmarks/hsplines/bridge.ts /build/
RUN python /build/build_engine.py /opt/hsplines
COPY game_first_exam/benchmarks/hsplines/demo_fonts.py /build/
RUN python /build/demo_fonts.py
