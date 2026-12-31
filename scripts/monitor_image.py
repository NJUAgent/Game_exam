"""Assemble the monitor from a published runtime and the pinned sources, before Harbor starts."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile

import files_image
from task_conventions import rcb_monitor_inject as inject

BASE = "ghcr.io/mll-lab-nu/efe:monitor-0.5.0@sha256:ecc5f24f1516ca11711d7c2d3ac07c89f79cd9220812c1244498ec71e352402a"


def _layer():
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for name in sorted(inject.CODE):
            code = (inject.SRC / name).read_bytes()
            if hashlib.sha256(code).hexdigest() != inject.CONTENTS[name]:
                raise ValueError(f"monitor source differs from CONTENTS: {name}")
            entry = tarfile.TarInfo(f"{inject.CODE_DIR.lstrip('/')}/{name}")
            entry.size, entry.mode, entry.mtime = len(code), 0o644, files_image.DIR_MTIME
            tar.addfile(entry, io.BytesIO(code))
    return data.getvalue()


def archive(base, out):
    """Read only content-addressed blobs, never extract an image into the checkout."""
    with tarfile.open(base) as tar:
        def blob(digest):
            data = tar.extractfile("blobs/sha256/" + digest.removeprefix("sha256:")).read()
            if files_image._digest(data) != digest:
                raise ValueError(f"wrong base image blob: {digest}")
            return data

        manifest = json.loads(blob(BASE.split("@")[1]))
        config = json.loads(blob(manifest["config"]["digest"]))
        layers = manifest["layers"]
        blobs = {layer["digest"]: blob(layer["digest"]) for layer in layers}

    # The published base uses Docker v2 gzip layers. Keep each compressed blob byte-for-byte.
    for layer in layers:
        if layer["mediaType"] != "application/vnd.docker.image.rootfs.diff.tar.gzip":
            raise ValueError("unexpected monitor base layer type")
        layer["mediaType"] = files_image.LAYER + "+gzip"

    def descriptor(data, media_type):
        digest = files_image._digest(data)
        blobs[digest] = data
        return {"mediaType": media_type, "size": len(data), "digest": digest}

    layers.append(descriptor(_layer(), files_image.LAYER))
    config["rootfs"]["diff_ids"].append(layers[-1]["digest"])
    config["history"].append({"created_by": "COPY pinned monitor sources"})
    manifest["config"] = descriptor(files_image._json(config), files_image.CONFIG)
    manifest["mediaType"] = files_image.MANIFEST
    return files_image.write_archive(inject.IMAGE.split("@")[0], files_image._json(manifest), blobs, out)


def _present(ref):
    return subprocess.run(["docker", "image", "inspect", ref], capture_output=True, timeout=60).returncode == 0


def ensure():
    """Never load a different digest or contact a registry from a running task."""
    if _present(inject.IMAGE):
        return
    if not files_image.containerd_store():
        raise RuntimeError("local monitor assembly requires Docker's containerd image store")
    if not _present(BASE):
        subprocess.run(["docker", "pull", BASE], check=True, timeout=900)
    with tempfile.TemporaryDirectory() as tmp:
        base, image = Path(tmp) / "base.tar", Path(tmp) / "monitor.tar"
        subprocess.run(["docker", "save", "-o", base, BASE], check=True, timeout=300)
        with image.open("wb") as out:
            digest = archive(base, out)
        if digest != inject.IMAGE.split("@")[1]:
            raise ValueError(f"monitor digest mismatch: {digest} vs {inject.IMAGE}")
        subprocess.run(["docker", "load", "-q", "-i", image], check=True, timeout=300)
    if not _present(inject.IMAGE):
        raise RuntimeError(f"Docker cannot resolve {inject.IMAGE} after loading it")


if __name__ == "__main__":
    ensure()
