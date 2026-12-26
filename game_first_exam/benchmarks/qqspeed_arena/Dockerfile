# Build from the pinned original runtime, e.g. game-tests:qqspeed built by the repository.
ARG RUNTIME=game-tests:qqspeed
FROM ${RUNTIME}
WORKDIR /repo
COPY game_first_exam/runtime/ game_first_exam/runtime/
COPY game_first_exam/benchmarks/qqspeed/ game_first_exam/benchmarks/qqspeed/
COPY game_first_exam/benchmarks/qqspeed_arena/ game_first_exam/benchmarks/qqspeed_arena/
RUN chmod 755 game_first_exam/benchmarks/qqspeed && chmod 644 game_first_exam/benchmarks/qqspeed/sandbox.py
ENV PYTHONDONTWRITEBYTECODE=1 QQSPEED_HTML=/srv/upstream.html
ENTRYPOINT ["python3","game_first_exam/benchmarks/qqspeed_arena/preflight.py"]
