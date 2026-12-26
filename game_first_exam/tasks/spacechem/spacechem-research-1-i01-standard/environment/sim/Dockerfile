FROM docker.io/library/python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
ENV PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /requirements.txt /requirements.txt
RUN --mount=type=cache,id=spacechem-cp312,target=/wheels pip install --no-index --find-links=/wheels --no-deps -r /requirements.txt || pip install --no-cache-dir --no-deps -r /requirements.txt
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /server.py /srv/server.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /reducers.py /srv/reducers.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /config_schema.py /srv/config_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /contracts.py /srv/contracts.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /encoding.py /srv/encoding.py
COPY --from=ghcr.io/mll-lab-nu/efe:game-files-0.7.3@sha256:cc2e815a7a251786b5bd01608ca446d7859a757567ce6713e1c96e147a5fd451 /recording.py /srv/recording.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /adapter.py /srv/adapter.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /instance_schema.py /srv/instance_schema.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/LICENSE /srv/schem/LICENSE
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/__init__.py /srv/schem/__init__.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/_version.py /srv/schem/_version.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/components.py /srv/schem/components.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/elements.py /srv/schem/elements.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/exceptions.py /srv/schem/exceptions.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/grid.py /srv/schem/grid.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/level.py /srv/schem/level.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/levels.py /srv/schem/levels.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/molecule.py /srv/schem/molecule.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/precognition.py /srv/schem/precognition.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/schem_random.py /srv/schem/schem_random.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/solution.py /srv/schem/solution.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/terrains.py /srv/schem/terrains.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /schem/waldo.py /srv/schem/waldo.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /scoring.py /srv/scoring.py
COPY --from=ghcr.io/mll-lab-nu/efe:spacechem-files-0.2.0@sha256:77a0330f5641c30e175adc857ead4ac182fed157e1e2bbe337d9007d130c4848 /simulation.py /srv/simulation.py
COPY instance.json /srv/instance.json
WORKDIR /srv
CMD ["python3", "/srv/server.py"]
