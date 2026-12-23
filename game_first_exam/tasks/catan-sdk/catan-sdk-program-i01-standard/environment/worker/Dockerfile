FROM game-exam-catan:ee0632d7d03847f0f652c5723fba12b03115906e AS sdk
# Only public engine and Python dependencies enter the player image or its layers.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
COPY --from=sdk /usr/local/lib/python3.12/site-packages/ /usr/local/lib/python3.12/site-packages/
COPY --from=sdk /sdk/catan/board/ /sdk/catan/board/
COPY --from=sdk /sdk/catan/engine/ /sdk/catan/engine/
COPY --from=sdk /sdk/catan/models/ /sdk/catan/models/
COPY --from=sdk /sdk/catan/players/__init__.py /sdk/catan/players/basic_player.py /sdk/catan/players/helpers.py /sdk/catan/players/
COPY --from=sdk /sdk/catan/player.py /sdk/catan/game.py /sdk/catan/config.py /sdk/catan/diff.py /sdk/catan/
ENV PYTHONPATH=/sdk
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:catan-sdk-files-0.6.1@sha256:ac542cb02e77934367b1b00ffd4bf6e53c0a8b825bbddb532b0f3180edbda934 /worker.py /offline.py /
ENV CALLBACK_CPU=0.5
