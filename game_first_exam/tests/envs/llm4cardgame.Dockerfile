FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1
COPY game_first_exam/tests/envs/locks/llm4cardgame.txt /requirements.txt
RUN pip install --no-cache-dir --no-deps "rlcard @ https://files.pythonhosted.org/packages/d4/d2/6bb5b8d6743c7846a03187cf7d5d7cb73cee94aa129a57f449310bdf33be/rlcard-1.2.0.tar.gz#sha256=d8e74211cecb44e9b1ee37c18a9014fa5c5549af5f4fc25cd643eb591e15520b" \
    && pip install --no-cache-dir --no-deps -r /requirements.txt && pip check
WORKDIR /repo
