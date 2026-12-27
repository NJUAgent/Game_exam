FROM game-exam-collab-grader:d7ae1aa5e63d8ec076e96ee437fcbbd095278ef4-ebeba2950cce
ENV MODEL=gpt-4o
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /grade.py /config_schema.py /reducers.py /tests/
COPY --from=ghcr.io/mll-lab-nu/efe:collab-overcooked-files-0.5.3@sha256:68d7dc0dd00f47d7a5c38dc62e6668690cc17ecc5a76647fc8a7197bc4f8c4bd /instance_schema.py /metric_rules.py /verify.py /native_grade.py /tests/
COPY test.sh instance.json /tests/
RUN chmod +x /tests/test.sh
COPY --from=ghcr.io/mll-lab-nu/efe:episode-evidence-files-0.1.0@sha256:7b16dc3a955483bb3c1ff513afe63a098510c361ec5972d6674b43a5a656a5c5 /episode_evidence.py /tests/episode_evidence.py
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
