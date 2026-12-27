FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONHASHSEED=0 PYTHONPATH=/opt/native
COPY game_first_exam/benchmarks/textcraft/requirements.txt /requirements.txt
RUN pip install --no-cache-dir -r /requirements.txt
COPY game_first_exam/benchmarks/textcraft/install_engine.py /install_engine.py
RUN python /install_engine.py /opt/native
WORKDIR /repo
