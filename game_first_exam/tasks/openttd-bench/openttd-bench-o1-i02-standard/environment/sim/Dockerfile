FROM game-exam-openttd:866ac7696a138ee242891e9659b4bb49318902a2
ENTRYPOINT []
USER root
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.2@sha256:4f9bdb16e7f6450a525df04e4117df9ccf156b84186f652ab4929e27130b8913 /server.py /opt/openttd/adapter.py
COPY --from=game-exam-common-tests:local /usr/local/lib/python3.12/site-packages/ /srv/media/
ENV PYTHONPATH=/opt/openttd:/opt/openttd/client:/srv/media
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.2@sha256:4f9bdb16e7f6450a525df04e4117df9ccf156b84186f652ab4929e27130b8913 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.2@sha256:4f9bdb16e7f6450a525df04e4117df9ccf156b84186f652ab4929e27130b8913 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.2@sha256:4f9bdb16e7f6450a525df04e4117df9ccf156b84186f652ab4929e27130b8913 /service.py /srv/service.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.2@sha256:4f9bdb16e7f6450a525df04e4117df9ccf156b84186f652ab4929e27130b8913 /metric_rules.py /srv/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:openttd-bench-files-0.3.2@sha256:4f9bdb16e7f6450a525df04e4117df9ccf156b84186f652ab4929e27130b8913 /server.py /srv/rail_native.py
COPY instance.json /srv/instance.json
RUN python -c 'import json; json.dump(json.load(open("/srv/instance.json"))["native"], open("/instance.json","w"))'
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /srv/episode_evidence.py
