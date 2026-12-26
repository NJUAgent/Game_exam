# Mini Metro files

Build with `python scripts/files_image.py build minimetro-files`. The simulator copies the MIT-licensed player runtime, adapter, instance schema and dependencies. The verifier takes only the schema and metric checks from this image. The main image does not use it. Provenance is recorded in [SOURCE.json](../../benchmarks/minimetro/SOURCE.json).
