FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
WORKDIR /app
COPY --from=ghcr.io/mll-lab-nu/efe:codingame-files-1.0.3@sha256:3522248d945fc09276220d4534b034580f5d72e9fac16bec690d2dc00e228803 /practice_client.py /opt/practice-client.py
COPY --from=ghcr.io/mll-lab-nu/efe:codingame-files-1.0.3@sha256:3522248d945fc09276220d4534b034580f5d72e9fac16bec690d2dc00e228803 /manuals/selenia.md /app/manual.md
RUN chmod 444 /app/manual.md
COPY practice-launcher /usr/local/bin/codingame-practice
RUN chmod 755 /usr/local/bin/codingame-practice && mkdir -p /app/output
