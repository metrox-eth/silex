#!/usr/bin/env bash
# Source from a shell or invoke through run.sh. No activation or device operations.
SILEX_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export SILEX_ROOT
export PYTHONPATH="$SILEX_ROOT/control:$SILEX_ROOT/perception:$SILEX_ROOT/collection:$SILEX_ROOT/collection/navigation:$SILEX_ROOT/collection/positioning:$SILEX_ROOT/collection/positioning/thermal-rc"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
export YOLO_OFFLINE=True YOLO_AUTOINSTALL=False HF_HUB_OFFLINE=1
export YOLO_CONFIG_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/silex/ultralytics"
export MPLCONFIGDIR="${XDG_CACHE_HOME:-$HOME/.cache}/silex/mpl"
