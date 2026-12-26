FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
WORKDIR /app
COPY --from=ghcr.io/mll-lab-nu/efe:codingame-files-1.0.2@sha256:2d2fb546d0dee98290bdfff5cbcaace5072e803476f9a8659f52fdd7db83a108 /practice_client.py /opt/practice-client.py
COPY --from=ghcr.io/mll-lab-nu/efe:codingame-files-1.0.2@sha256:2d2fb546d0dee98290bdfff5cbcaace5072e803476f9a8659f52fdd7db83a108 /manuals/selenia.md /app/manual.md
RUN chmod 444 /app/manual.md
COPY practice-launcher /usr/local/bin/codingame-practice
RUN chmod 755 /usr/local/bin/codingame-practice && mkdir -p /app/output
