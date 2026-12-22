#!/bin/sh
set -eu
test -s README.md
test -s AGENTS.md
python3 -m unittest discover -s shared/tests
python3 shared/tools/check_workflow_contracts.py
python3 shared/tools/sync_tracker.py --check
python3 shared/tools/check_public_template.py
git diff --check
