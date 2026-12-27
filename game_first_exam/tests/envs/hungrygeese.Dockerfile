FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
COPY game_first_exam/benchmarks/hungrygeese/requirements.txt /srv/requirements.txt
ENV PYTHONHASHSEED=0 SDL_VIDEODRIVER=dummy OPENBLAS_NUM_THREADS=1 PYTHONUNBUFFERED=1
RUN pip install --no-cache-dir -r /srv/requirements.txt
COPY game_first_exam/benchmarks/hungrygeese/install_engine.py /srv/install_engine.py
RUN python /srv/install_engine.py /srv
ENV PYTHONPATH=/srv
WORKDIR /repo
