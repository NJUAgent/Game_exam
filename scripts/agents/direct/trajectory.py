"""Preserve the Direct event path, metadata and ATIF identity."""
from agents.common import trajectory

# FM packets and live commands can span thousands of decisions.
_MAX_LOG = 128 * 1024 * 1024


def populate(logs_dir, context, version):
    trajectory.populate(logs_dir, context, version, agent_name="direct-model", log_key="direct",
                        max_log=_MAX_LOG, max_line=2 * 1024 * 1024)
