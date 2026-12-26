"""POGEMA uses GameClient with a timed registration window for the two batch exams."""
from benchmark_tools import client_exam

validate_instance = client_exam.validate_instance
validate_layout = client_exam.validate_layout


def describe_interface(instance, mode):
    view = client_exam.describe_interface(instance, mode)
    if instance["family"] in ("practice16", "practice32"):
        view.update(action_method="request", action_mode="policy", timing="practice-and-submit")
    return view


def cutoff_note(bench, name, mode):
    if name in ("pogema-practice16-i01-standard", "pogema-practice32-i01-standard"):
        return ("Your practice, coding and registration share this wall-clock budget. Check the trial clock in "
                "/run/rcb-limits/usage.json. On expiry the last registered candidate is sealed. "
                "All ten formal games use a separate execution budget after your session ends.")
