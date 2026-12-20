# syntax=docker/dockerfile:1.7
FROM python:3.10-slim-bookworm AS base
WORKDIR /bench/src
ENV PYTHONUTF8=1 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/bench/src:/bench/lib:/integration
COPY --from=upstream /LICENSE /licenses/Collab-Overcooked
COPY --from=upstream /lib/overcooked_ai/LICENSE /licenses/Overcooked-AI

FROM base AS dependencies
COPY requirements.txt /requirements.txt
RUN pip install --no-cache-dir -r /requirements.txt

FROM dependencies AS role
COPY --from=upstream /src/collab/modules.py /src/collab/utils.py /src/collab/web_util.py ./collab/
COPY --from=upstream /lib/overcooked_ai/overcooked_ai_py/mdp/actions.py /bench/lib/overcooked_ai_py/mdp/actions.py
COPY --from=upstream /lib/llama_tokenizer /bench/lib/llama_tokenizer
ENV TIKTOKEN_CACHE_DIR=/opt/tokens
RUN python -c "import tiktoken; tiktoken.encoding_for_model('gpt-4')"
RUN touch openai_key.txt
USER 65534:65534

FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS codex
RUN apt-get update && apt-get install -y --no-install-recommends bash ca-certificates curl git nodejs npm \
    && rm -rf /var/lib/apt/lists/* \
    && npm install -g @openai/codex@0.167.1 && npm cache clean --force \
    && useradd --create-home player && mkdir -p /app/output /logs/agent \
    && chown -R player:player /app /logs/agent
RUN mkdir -p /run/rcb-limits && ln -s /role/usage.json /run/rcb-limits/usage.json
WORKDIR /app
ENV HOME=/home/player PYTHONPATH=/opt/game
USER player
CMD ["sleep", "infinity"]

FROM dependencies AS engine
COPY --from=upstream /lib/overcooked_ai/overcooked_ai_py /bench/lib/overcooked_ai_py
COPY --from=upstream /lib/overcooked_ai/setup.py /bench/lib/setup.py
RUN pip install --no-deps -e ../lib

FROM engine AS sim
ENV HOME=/tmp
RUN pip install --no-cache-dir imageio==2.34.2 imageio-ffmpeg==0.5.1 pillow==10.4.0
COPY --from=upstream /src/collab ./collab
COPY --from=upstream /lib/overcooked_ai/overcooked_ai_js/assets/chefs.png /lib/overcooked_ai/overcooked_ai_js/assets/chefs.json /lib/overcooked_ai/overcooked_ai_js/assets/objects.png /lib/overcooked_ai/overcooked_ai_js/assets/objects.json /lib/overcooked_ai/overcooked_ai_js/assets/terrain.png /lib/overcooked_ai/overcooked_ai_js/assets/terrain.json /bench/replay-assets/
COPY --from=upstream /src/main.py /src/utils.py ./
COPY --from=upstream /src/prompts/gpt ./prompts/gpt
COPY --from=upstream /src/prompts/recipe ./prompts/recipe
RUN touch openai_key.txt && mkdir -p /channels/Chef /channels/Assistant /channels/Similarity /status /evidence /data && chown -R 65534:65534 /channels /status /evidence /data /bench/lib/overcooked_ai_py/data/planners && chmod 777 /channels/* /status
USER 65534:65534

FROM engine AS grader
COPY --from=upstream /src/eval_utils.py /src/time_step.py ./
COPY --from=upstream /src/prompts/reference ./prompts/reference
