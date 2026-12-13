#!/usr/bin/env bash
# Run a Real2Worlds2Real Isaac app (real2sim/apps/*.py) with this repository's Isaac Sim 6.2 (envs/isaac62).
#   bash scripts/run_isaac62.sh apps/robot_build.py rby1_dg5f --force
# Same as the GUI's 6.2 setting: upstream tools/run_isaac.sh with ISAAC_RUNTIME=host and ISAAC_PYTHON=envs/isaac62,
# REAL2SIM_ISAAC_PROFILE=6.2. It also points real2sim/.env.local at envs/isaac62 (a marked block; your own lines stay).
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
PY="$ROOT/envs/isaac62/bin/python"
[ -x "$PY" ] || { echo "envs/isaac62 is missing: bash scripts/setup.sh --isaac62" >&2; exit 1; }
[ $# -gt 0 ] || { sed -n '2,5p' "$0"; exit 2; }
"$ROOT/.venv/bin/python" -c "import sys; sys.path.insert(0, 'real2sim_gui'); import agent; agent.sync_env_local('6.2')"
unset PYTHONPATH PYTHONHOME VIRTUAL_ENV
export REAL2SIM_ISAAC_PROFILE=6.2 ISAAC_RUNTIME=host ISAAC_PYTHON="$PY" OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
cd "$ROOT/real2worlds2real/real2sim"
exec tools/run_isaac.sh "$@"
