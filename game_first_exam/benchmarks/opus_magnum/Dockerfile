FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64 AS build
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates gcc git libc6-dev make \
    && rm -rf /var/lib/apt/lists/*
RUN git init /omsim \
    && git -C /omsim fetch --depth=1 https://github.com/ianh/omsim.git 7f2f44786915b75381c6ddb5e2b75c8775cb678e \
    && git -C /omsim checkout --detach FETCH_HEAD \
    && make -C /omsim omsim

FROM python:3.12-slim-bookworm@sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64
COPY --from=build /omsim/omsim /usr/local/bin/omsim
COPY --from=build /omsim/COPYING /usr/share/doc/omsim/COPYING
ENV PYTHONDONTWRITEBYTECODE=1
USER 10001:10001
ENTRYPOINT ["/usr/local/bin/omsim"]
