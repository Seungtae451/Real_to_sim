#!/usr/bin/env bash
# Start the Real to Sim GUI on http://127.0.0.1:7880/ (extra args pass through, e.g. --port 7881 --no-browser).
set -euo pipefail
cd "$(dirname "$0")/.."
[ -x .venv/bin/python ] || { echo "Run setup first:  bash scripts/setup.sh"; exit 1; }
# ROS / conda PYTHONPATH would leak foreign packages into the environment.
[ "${R2S_KEEP_PYTHONPATH:-0}" = "1" ] || unset PYTHONPATH PYTHONHOME
export PATH="$HOME/.local/bin:$PWD/.tools/bin:$PATH"   # where setup.sh puts claude and uv
exec .venv/bin/python real2sim_gui/real2sim_gui.py "$@"
