FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV MPLBACKEND=Agg PYTHONUNBUFFERED=1
COPY game_first_exam/benchmarks/gamebench/requirements.txt /requirements.txt
RUN pip install --no-cache-dir --only-binary=:all: --no-deps -r /requirements.txt && pip check
WORKDIR /repo
