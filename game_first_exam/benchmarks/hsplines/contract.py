"""Standard GameClient with a bounded, post-seal rendering step on the simulator."""
from pathlib import Path

from benchmark_tools import client_exam

validate_instance = client_exam.validate_instance
describe_interface = client_exam.describe_interface

_RENDER = (
    " || exit 1; mkdir -p /data/demo && cd /data/demo && timeout -k 5 540 python3 /srv/demo.py || "
    """{ test -f demo.json || echo '{"status":"error","error":"render_timeout_or_failure"}' """
    "> demo.json; true; }"
)


def validate_layout(exam, schema, *, images, schema_file):
    hooks = exam.config["verifier"]["collect"]
    sim = hooks[-1]
    command = sim.get("command", "")
    if (exam.mode != "standard" or sim["service"] != "sim" or sim.get("timeout_sec") != 600
            or not command.endswith(_RENDER)
            or {"source": str(Path("/data") / "demo") + "/", "service": "sim"} not in exam.config["artifacts"]):
        raise ValueError(f"{exam.name}: missing or invalid post-seal city demo")
    # Validate the actual seal command and collection order using the common rules.
    seal = dict(sim, command=command.removesuffix(_RENDER), timeout_sec=600 - 540 - 5)
    verifier = dict(exam.config["verifier"], collect=[*hooks[:-1], seal])
    standard = exam._replace(config=dict(exam.config, verifier=verifier))
    return client_exam.validate_layout(standard, schema, images=images, schema_file=schema_file)
