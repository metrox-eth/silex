#!/usr/bin/env bash
# Rebuild the recorded paper approach and both resumes. No hardware imports.
set -euo pipefail
umask 077
ROOT=$(cd "$(dirname "$0")/.." && pwd)
: "${ELROBOT_IK:?Set ELROBOT_IK to the NormaCore IK src directory}"
: "${ELROBOT_MODEL:?Set ELROBOT_MODEL to the folder with elrobot_follower.urdf and assets}"
export ELROBOT_MODEL=$(cd "$ELROBOT_MODEL" && pwd)
IK=$(cd "$ELROBOT_IK" && pwd)
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$IK:$ROOT/planning:$ROOT/collection/navigation${PYTHONPATH:+:$PYTHONPATH}"
PY="${SILEX_PLAN_PYTHON:-python3}"
WORK=$(mktemp -d "${TMPDIR:-/tmp}/silex-plan.XXXXXXXX")
echo "Working in $WORK"
cp -R "$ROOT/example/." "$WORK/"
cd "$WORK"
target=view-20261229-190926
for action in ridge_solve verify_arc early_roll carry6_check rejoin6;do
    "$PY" -B "$ROOT/planning/$action.py" model "$target" over0 >"$action.log" 2>&1 || { tail -25 "$action.log";exit 1; }
    if [[ "$action" == ridge_solve ]];then cp "$target/ridge-solution.json" "$target/candidate.json";fi
    echo "$action passed"
done
"$PY" -B "$ROOT/planning/prepare.py" "$target" over0
"$PY" - "$ROOT/example/navigation" "$target" <<'PY'
from pathlib import Path
import json, sys
expected, rebuilt = map(Path, sys.argv[1:])
for name in ("pick-plan", "carry6", "rejoin6", "early_roll"):
    src = json.loads((expected / (name + ".json")).read_text())
    path = Path("navigation") if name == "pick-plan" else rebuilt
    got = json.loads((path / (name + ".json")).read_text())
    if got != src:
        raise SystemExit(f"{name} differs from the workshop data. Inspect numerical and solver differences in {path}.")
    print(name, "matches the workshop data")
PY
