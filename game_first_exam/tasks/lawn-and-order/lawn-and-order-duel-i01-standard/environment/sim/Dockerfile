# >>> images/tabletopgames-native/Dockerfile
FROM docker.io/library/maven:3.9.6-eclipse-temurin-21@sha256:8d63d4c1902cb12d9e79a70671b18ebe26358cb592561af33ca1808f00d935cb AS tag_builder
ADD --checksum=sha256:e87d67fe38aa5d57c9dcb71960e7c368cf804adb225a6b44aca137ddc2dca6fe https://codeload.github.com/GAIGResearch/TabletopGames/tar.gz/d2d644844e130574863af466473e6a93d52530c3 /tmp/tag.tar.gz
WORKDIR /tag
RUN tar -xzf /tmp/tag.tar.gz --strip-components=1 \
    && mvn -B -Dmaven.test.skip=true -Dassembly.skipAssembly=true package \
    && mvn -B org.apache.maven.plugins:maven-dependency-plugin:3.8.1:copy-dependencies -DincludeScope=runtime -DoutputDirectory=/tag/lib \
    && cp target/ModernBoardGame-*.jar /tag/tag.jar

FROM docker.io/library/eclipse-temurin:21-jre@sha256:6685f53f44eb3e4878625c6995e05384066e9d400df2eb18fcc7888740492ec7 AS tag_jre

FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db AS tag_native
RUN apt-get update \
    && apt-get install -y --no-install-recommends xvfb xauth fontconfig fonts-dejavu-core libfreetype6 libxrender1 libxtst6 libxi6 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=tag_jre /opt/java/openjdk /opt/java/openjdk
COPY --from=tag_builder /tag/tag.jar /tag/LICENSE /opt/tag/
COPY --from=tag_builder /tag/lib /opt/tag/lib
COPY --from=tag_builder /tag/data /opt/tag/data
ENV PATH="/opt/java/openjdk/bin:${PATH}" PYTHONUNBUFFERED=1
# <<< images/tabletopgames-native/Dockerfile

FROM tag_builder AS tag_bridge
COPY --from=ghcr.io/mll-lab-nu/efe:tabletopgames-files-1.1.0@sha256:95c9ad8484bbf159af5e1c430d3a995e0c5d1e6caaf1bab136d6253c89d017e8 /tabletopgames/TagBridge.java /tag/TagBridge.java
RUN javac -cp '/tag/tag.jar:/tag/lib/*' -d /tag/bridge /tag/TagBridge.java

FROM tag_native
COPY --from=tag_bridge /tag/bridge /opt/tag/bridge
COPY --from=ghcr.io/mll-lab-nu/efe:tabletopgames-files-1.1.0@sha256:95c9ad8484bbf159af5e1c430d3a995e0c5d1e6caaf1bab136d6253c89d017e8 /tabletopgames/requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir --only-binary=:all: --no-deps -r /srv/requirements.txt && pip check
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /contracts.py /config_schema.py /reducers.py /encoding.py /recording.py /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:tabletopgames-files-1.1.0@sha256:95c9ad8484bbf159af5e1c430d3a995e0c5d1e6caaf1bab136d6253c89d017e8 /tabletopgames/tag_adapter.py /tabletopgames/tag_metrics.py /tabletopgames/tag_schema.py /tabletopgames/tag_server.py /tabletopgames/tag-display.sh /srv/
COPY --from=ghcr.io/mll-lab-nu/efe:tabletopgames-files-1.1.0@sha256:95c9ad8484bbf159af5e1c430d3a995e0c5d1e6caaf1bab136d6253c89d017e8 /lawn-and-order/adapter.py /lawn-and-order/instance_schema.py /srv/
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["sh", "/srv/tag-display.sh", "python3", "/srv/tag_server.py"]
