"""Preserve the Direct event path, metadata and ATIF identity."""
from agents.common import trajectory

_MAX_LOG = trajectory._MAX_LOG


def populate(logs_dir, context, version):
    trajectory.populate(logs_dir, context, version, agent_name="direct-model", log_key="direct", max_log=_MAX_LOG)
