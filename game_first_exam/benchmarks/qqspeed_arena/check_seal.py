"""Verify a qualifying upload as inert data in the separate Harbor verifier."""
import hashlib
import json
from pathlib import Path

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def verify(root,profile):
    read=lambda f:json.loads((root/f).read_text())
    result=read("final.json")
    receipt=result["receipt"]
    if result["profile"]!=profile:
        raise ValueError("wrong qualification")
    if result["renderer"] and not all(s in result["renderer"] for s in ("NVIDIA","Vulkan")):
        raise ValueError("backend")
    if receipt is None:
        if (root/"sealed.json").exists() or (root/"accepted.json").exists():
            raise ValueError("missing receipt")
        return False
    raw=read("sealed.json")
    if (read("accepted.json")!=raw or receipt!={"version":raw["version"],"sha256":digest(raw)}
            or raw["task"]!=digest(profile)):
        raise ValueError("mismatched receipt")
    return True


if __name__=="__main__":
    ok=verify(Path("/data"),json.loads(Path("/tests/arena.json").read_text()))
    out=Path("/logs/verifier")
    (out/"reward.json").write_text(json.dumps(dict(accepted=int(ok),result_valid=1)))
    (out/"metrics.json").write_text(json.dumps(dict(stage="qualification",accepted=ok,result_valid=True)))
