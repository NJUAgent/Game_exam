"""Preserve the Direct event path, metadata and ATIF identity."""
from agents.common import trajectory

# FM packets and live commands can span thousands of decisions.
_MAX_LOG = 128 * 1024 * 1024


def populate(logs_dir, context, version):
    trajectory.populate(logs_dir, context, version, agent_name="direct-model", log_key="direct",
                        max_log=_MAX_LOG, max_line=2 * 1024 * 1024)

    # Bind the actual collected files after ATIF conversion. A missing camera
    # frame must not erase the original Harbor record or count as verified.
    from benchmark_tools.direct_evidence import evidence_digest
    try:
        context.metadata["direct_evidence_sha256"] = evidence_digest(logs_dir)
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        context.metadata["trajectory_complete"] = False
