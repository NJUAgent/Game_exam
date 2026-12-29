# Holding Pattern files-only image

`FILES.json` binds the adapter, WASM controller bridge, radar replay template,
configuration/metric checks and dependency locks. The simulator Dockerfile
downloads the upstream MIT game at a pinned archive checksum; neither upstream
engine files nor benchmark reference programs are copied into the agent image.

```sh
python scripts/files_image.py build holding-pattern-files
```
