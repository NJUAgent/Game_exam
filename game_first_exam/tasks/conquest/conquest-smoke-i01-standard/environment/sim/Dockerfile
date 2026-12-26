FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN python -c "import urllib.request, hashlib, tarfile; p='/tmp/node.tar.xz'; urllib.request.urlretrieve('https://nodejs.org/dist/v22.23.4/node-v22.23.4-linux-x64.tar.xz',p); assert hashlib.file_digest(open(p,'rb'),'sha256').hexdigest() == '1805bcd35e6815559bd2eb97db438d3fdb0eb3a5e6a977b7c1badca76337e9ce'; tarfile.open(p).extractall('/opt',filter='data')" && rm /tmp/node.tar.xz
ENV PATH=/opt/node-v22.23.4-linux-x64/bin:$PATH
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jdk-headless && rm -rf /var/lib/apt/lists/*
WORKDIR /srv
COPY --from=ghcr.io/mll-lab-nu/efe:conquest-files-2.1.0@sha256:7742378e0bfba8a2321ecbc3b6886b4954593fee84104bd9970314c21c88f8b1 /package.json /package-lock.json /srv/
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY --from=ghcr.io/mll-lab-nu/efe:conquest-files-2.1.0@sha256:7742378e0bfba8a2321ecbc3b6886b4954593fee84104bd9970314c21c88f8b1 /native/ /srv/native/
RUN mkdir classes && javac -encoding UTF-8 -d classes $(find native -name '*.java')
COPY --from=ghcr.io/mll-lab-nu/efe:conquest-files-2.1.0@sha256:7742378e0bfba8a2321ecbc3b6886b4954593fee84104bd9970314c21c88f8b1 /kit/starter.js /srv/kit/
COPY --from=ghcr.io/mll-lab-nu/efe:conquest-files-2.1.0@sha256:7742378e0bfba8a2321ecbc3b6886b4954593fee84104bd9970314c21c88f8b1 /SOURCE.json /adapter.py /instance_schema.py /practice.py /practice_bot.js /srv/
COPY instance.json /srv/instance.json
RUN mkdir -p /data
