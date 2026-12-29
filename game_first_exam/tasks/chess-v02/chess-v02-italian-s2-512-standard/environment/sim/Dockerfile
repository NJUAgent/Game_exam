FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 PYGAME_HIDE_SUPPORT_PROMPT=1 SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy
COPY --from=ghcr.io/mll-lab-nu/efe:chess-files-0.1.4@sha256:4d7f50036901c1682ae23e038182944bb38891443fa9b10a27bfaee18c6199fe /build-requirements.txt /chess-requirements.txt /requirements.txt /locks/
RUN pip install --require-hashes --retries 0 --timeout 30 -r /locks/build-requirements.txt \
    && pip install --require-hashes --no-build-isolation --retries 0 --timeout 30 -r /locks/requirements.txt \
    && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /reducers.py /config_schema.py /contracts.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:chess-files-0.1.4@sha256:4d7f50036901c1682ae23e038182944bb38891443fa9b10a27bfaee18c6199fe /adapter.py /srv/chess_native_adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:chess-files-0.1.4@sha256:4d7f50036901c1682ae23e038182944bb38891443fa9b10a27bfaee18c6199fe /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:chess-files-0.1.4@sha256:4d7f50036901c1682ae23e038182944bb38891443fa9b10a27bfaee18c6199fe /opponent.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:chess-research-files-0.1.1@sha256:7e7966b049effe4fdddd7d688e2c4e7e2ada872231bff68d4bc3459d7852c64f /opponent_policy.py /srv/base_opponent_policy.py
COPY --from=ghcr.io/mll-lab-nu/efe:chess-research-files-0.1.1@sha256:7e7966b049effe4fdddd7d688e2c4e7e2ada872231bff68d4bc3459d7852c64f /search.py /repetition_guard.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:chess-v02-files-0.2.2@sha256:2043679868ab539a197e492e15c776035d72768aa83a1788688b0b8e2615c2d0 /instance_schema.py /opponent_policy.py /clock.py /stockfish_policy.py /legacy_stockfish_policy.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:chess-research-files-0.1.1@sha256:7e7966b049effe4fdddd7d688e2c4e7e2ada872231bff68d4bc3459d7852c64f /adapter.py /srv/chess_research_adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:chess-v02-files-0.2.2@sha256:2043679868ab539a197e492e15c776035d72768aa83a1788688b0b8e2615c2d0 /adapter.py /strict_server.py /srv/
ADD --checksum=sha256:09e953222dbe80aaea5c33dab265413b295cb8376418445c877708c61e31987d https://github.com/official-stockfish/Stockfish/releases/download/sf_17.1/stockfish-ubuntu-x86-64-avx2.tar /tmp/stockfish.tar
RUN mkdir -p /engine \
    && tar -xOf /tmp/stockfish.tar stockfish/stockfish-ubuntu-x86-64-avx2 > /engine/stockfish \
    && echo '7fecbc0b26454b62be5e3b237b58dc5666401b56e520aeb1b0bf8f53fa8f2ef3  /engine/stockfish' | sha256sum -c - \
    && tar -xOf /tmp/stockfish.tar stockfish/Copying.txt > /engine/Copying.txt \
    && chmod 755 /engine/stockfish && rm /tmp/stockfish.tar
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/strict_server.py"]
