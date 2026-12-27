# Connect Four threat search

Both the simulator and verifier for the 7-, 9- and 10-ply opponents load this same policy module. Run `python scripts/files_image.py build connectfour-threat-files` to build the files-only image locally. The suite also requires the shared `connectfour-files` image. Run `python game_first_exam/tests/benchmarks/connectfour/check_search.py` to replay the references and controls against the native environment.
