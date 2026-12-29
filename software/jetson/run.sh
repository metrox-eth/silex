#!/usr/bin/env bash
set -euo pipefail
umask 077
source "$(dirname "$0")/env.sh"
P="${SILEX_PYTHON:-python3}"
C="$SILEX_ROOT/collection"
N="$C/navigation"
case "${1:-help}" in
    check) exec "$P" "$SILEX_ROOT/control/silex.py" --check ;;
    listen) exec "$P" "$SILEX_ROOT/control/silex.py" --listen ;;
    status) exec "$P" "$SILEX_ROOT/control/status.py" --history ;;
    voice-wav) exec "$P" "$SILEX_ROOT/audio/line_clear.py" --render ;;
    voice) exec "$P" "$SILEX_ROOT/audio/line_clear.py" --once ;;
    simulate) exec "$P" "$N/follow.py" ;;
    survey|analyze)
        if [[ "$1" == survey ]]; then
            r="${SILEX_RUNS:-$HOME/.local/state/silex/scans}/view-$(date +%Y%m%d-%H%M%S)"
            "$P" "$C/minz.py" "$r"
        else
            r="${2:?Specify a recorded survey directory}"
        fi
        for stage in segments fold_replay detect summary;do
            "$P" "$C/$stage.py" "$r/minz"
        done
        "$P" "$C/positioning/approach.py" "$r"
        "$P" "$C/positioning/paper_survey.py" "$r"
        printf 'Survey saved in %s\n' "$r"
        ;;
    help|-h|--help)
        echo "Offline: simulate | voice-wav | analyze DIR"
        echo "Jetson: check | status | survey | voice | listen"
        echo "Only listen enables gamepad control. No command runs by default."
        ;;
    *) echo "Unknown mode. Use bash run.sh help." >&2; exit 2 ;;
esac
