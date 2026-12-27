FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 MPLBACKEND=Agg
COPY --from=ghcr.io/mll-lab-nu/efe:ptcg-files-0.2.0@sha256:b94be3ef01ff1b1579d5c3ef563aad750df1809a75ffcd805d2063e41a1e9cf8 /requirements.txt /srv/requirements.txt
RUN pip install --no-cache-dir -r /srv/requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.4@sha256:8d548f577f7601bd81f1f25e277a75393f9fa16f1ad40b3c1af59525d9800eec /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:ptcg-files-0.2.0@sha256:b94be3ef01ff1b1579d5c3ef563aad750df1809a75ffcd805d2063e41a1e9cf8 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:ptcg-files-0.2.0@sha256:b94be3ef01ff1b1579d5c3ef563aad750df1809a75ffcd805d2063e41a1e9cf8 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:ptcg-files-0.2.0@sha256:b94be3ef01ff1b1579d5c3ef563aad750df1809a75ffcd805d2063e41a1e9cf8 /replay_renderer.py /srv/replay_renderer.py
COPY --from=ghcr.io/mll-lab-nu/efe:ptcg-files-0.2.0@sha256:b94be3ef01ff1b1579d5c3ef563aad750df1809a75ffcd805d2063e41a1e9cf8 /react_agent.py /srv/react_agent.py
COPY --from=ghcr.io/mll-lab-nu/efe:ptcg-files-0.2.0@sha256:b94be3ef01ff1b1579d5c3ef563aad750df1809a75ffcd805d2063e41a1e9cf8 /card_images.json /srv/card_images.json
COPY --from=ghcr.io/mll-lab-nu/efe:opponent-files-0.1.0@sha256:52913bb95736faec0c23e90e4de77b7b6aafa334ffc94b557d63de47fb433ee1 /opponent.py /srv/opponent.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
