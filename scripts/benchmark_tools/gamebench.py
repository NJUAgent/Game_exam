"""GameBench-specific bindings on top of the standard live client contract."""
from benchmark_tools.client_exam import CUTOFF_NOTES, describe_interface, validate_instance


def validate_layout(exam, schema, *, images, schema_file):
    import files_image
    from benchmark_tools import client_exam

    mirror = client_exam.validate_layout(exam, schema, images=images, schema_file=schema_file)
    task, config, _ = exam
    if exam.mode != "standard" or config["agent"]["timeout_sec"] != 600:
        raise ValueError(f"{task.name}: GameBench requires a 600-second standard match")
    shared = schema_file.parent.parent / "gamebench"
    simulator = {"/srv/" + name: shared / name for name in
                 ("match_adapter.py", "match_server.py", "search.py", "requirements.txt")}
    simulator.update({"/srv/" + path.relative_to(shared).as_posix(): path
                      for path in (shared / "native").rglob("*")
                      if path.suffix == ".py" or path.name == "LICENSE.txt"})
    if schema.BENCHMARK == "santorini":
        simulator["/srv/santorini_search.py"] = schema_file.with_name("santorini_search.py")
    verifier = {"/tests/match_metrics.py": shared / "match_metrics.py"}
    for file, expected in (("environment/sim/Dockerfile", simulator), ("tests/Dockerfile", verifier)):
        copied, errors = files_image.copied_from(task / file, index=images)
        missing = [target for target, source in expected.items() if copied.get(target) != source]
        if errors or missing:
            raise ValueError(f"{task.name}: GameBench binding error in {file}: {errors or missing}")
    return mirror
