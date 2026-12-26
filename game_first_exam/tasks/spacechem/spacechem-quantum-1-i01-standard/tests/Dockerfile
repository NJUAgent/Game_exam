FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /requirements.txt /requirements.txt
RUN --mount=type=cache,id=spacechem-cp312,target=/wheels pip install --no-index --find-links=/wheels --no-deps -r /requirements.txt || pip install --no-cache-dir --no-deps -r /requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /grade.py /tests/grade.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /tests/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /tests/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /instance_schema.py /tests/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /metric_rules.py /tests/metric_rules.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/LICENSE /tests/schem/LICENSE
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/__init__.py /tests/schem/__init__.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/_version.py /tests/schem/_version.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/components.py /tests/schem/components.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/elements.py /tests/schem/elements.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/exceptions.py /tests/schem/exceptions.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/grid.py /tests/schem/grid.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/level.py /tests/schem/level.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/levels.py /tests/schem/levels.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/molecule.py /tests/schem/molecule.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/precognition.py /tests/schem/precognition.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/schem_random.py /tests/schem/schem_random.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/solution.py /tests/schem/solution.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/terrains.py /tests/schem/terrains.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/waldo.py /tests/schem/waldo.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /scoring.py /tests/scoring.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /simulation.py /tests/simulation.py
COPY test.sh instance.json /tests/
RUN chmod +x /tests/test.sh
# resources (PROTOCOL §6) # rcb-monitor
COPY --from=ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a /opt/rcb_monitor/rcb_limits.py /tests/rcb_limits.py
COPY rcb_limits.json /tests/rcb_limits.json
