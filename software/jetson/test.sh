#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
source ./env.sh
unset SILEX_TRIAL
PY="${SILEX_PYTHON:-python3}"
"$PY" control/tests/test_taps.py
"$PY" control/tests/test_manual.py
"$PY" -m unittest discover -s control/tests -p 'replay*.py'
"$PY" smoke.py
