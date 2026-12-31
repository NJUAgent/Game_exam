# Synthetic AgenticSTS contract fixture

`instance.json` describes only the Python HTTP contract tests. The all-zero
initial state digest is a sentinel, not a captured STS2 state. Its run identifier
is the synthetic string `fixture-run`; it is not a native game seed.

This directory is outside task discovery and is not a runnable Harbor task or
an evaluation suite. Tests must replace the sentinel with their synthetic
state digest before calling the common live game service. Passing these tests
does not establish native game behavior or seed reproducibility.
