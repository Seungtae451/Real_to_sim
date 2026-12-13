#!/usr/bin/env bash
# Isaac Sim 6.2 + Isaac Lab 3.0 in this repository's own environment (envs/isaac62). Called by
# `bash scripts/setup.sh --isaac62`; safe to re-run.
#
# For a PC where Isaac Sim 5.1 does not start (e.g. its RTX renderer crashes with a newer NVIDIA driver) but 6.2 does.
# Everything goes into envs/isaac62/ inside this folder: no conda, no system Python, no change to another Isaac Sim,
# Isaac Lab or Python on the PC, and no driver change. Delete envs/isaac62 to undo.
#
#  1. envs/isaac62: Python 3.12 venv (uv) with isaacsim[all,extscache]==6.2.0.0 and isaaclab==3.0.0 (pip wheels), the
#     way Isaac Lab documents it (uv overrides from Isaac Lab, wheels/isaac62/uv-overrides.txt). PyPI / PYPI_MIRROR
#     plus NVIDIA's index (pypi.nvidia.com, or ISAAC62_INDEX). Without NVIDIA's index it installs from PyPI alone and
#     Isaac Sim downloads the Kit extensions it lacks on its first start.
#  2. The CPU packages the Real2Worlds2Real apps import inside Isaac's Python (scipy, trimesh, plyfile, ...), pinned so
#     nothing Isaac Sim ships (numpy, torch, ...) changes.
#  3. envs/isaac62/isaaclab/isaaclab.sh: the `isaaclab.sh -p` entry the upstream launcher calls (REAL2SIM_ISAACLAB_ROOT).
#  4. patches/real2worlds2real-isaac62.patch on the submodule: robot USD build with the 6.x URDF importer, and the
#     simulator-version checks follow REAL2SIM_ISAAC_PROFILE (5.1 stays the default).
#  5. Checks: Isaac Sim 6.2 starts headless, then the robot USDs (robots/rby1, robots/rby1_dg5f) are built with it.
#
# Without NVIDIA's index, the Kit extensions are copied from an Isaac Sim 6.2 already on this PC (found like the GUI's
# "Isaac Sim 찾기", or ISAAC62_EXTS_FROM=<its folder>), else Isaac Sim downloads them from NVIDIA on its first start.
#
# Environment:  ISAAC62_INDEX=<NVIDIA index or its company mirror>  PYPI_MIRROR=<PyPI mirror>  ISAAC62_EXTSCACHE=0
#               ISAAC62_EXTS_FROM=<existing Isaac Sim 6.2>  ISAAC62_CHECK=0 (skip step 5)  ISAAC62_ROBOTS="rby1 rby1_dg5f"
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
ENV="$ROOT/envs/isaac62"
R2S="$ROOT/real2worlds2real/real2sim"
PATCH="$ROOT/patches/real2worlds2real-isaac62.patch"
SIM_VER=6.2.0.0
LAB_VER=3.0.0
say() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m%s\033[0m\n' "$*"; }
die() { printf '\n\033[1;31m%s\033[0m\n' "$*"; exit 1; }
export PATH="$ROOT/.tools/bin:$HOME/.local/bin:$PATH"
command -v uv >/dev/null || die "uv not found. Run bash scripts/setup.sh first."
[ -f "$R2S/AGENTS.md" ] || die "real2worlds2real is missing. Run bash scripts/setup.sh first."
case "$(uname -m)" in x86_64|aarch64) ;; *) die "Isaac Sim 6.2 wheels exist for x86_64 and aarch64 only." ;; esac
unset PYTHONPATH PYTHONHOME VIRTUAL_ENV CONDA_PREFIX
export UV_SYSTEM_CERTS="${UV_SYSTEM_CERTS:-true}"
uv help 2>/dev/null | grep -q -- --system-certs || export UV_NATIVE_TLS=1
# A package found on one index is otherwise never looked up on the next one (PyPI mirror + NVIDIA index).
export UV_INDEX_STRATEGY="${UV_INDEX_STRATEGY:-unsafe-best-match}"
export UV_HTTP_TIMEOUT="${UV_HTTP_TIMEOUT:-600}"
# Isaac Sim asks to accept its EULA on the first import; the launcher scripts accept it the same way.
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y PRIVACY_CONSENT=N

say "envs/isaac62: Python 3.12 (separate from .venv and from every other Python on this PC)"
if ! uv python find 3.12 >/dev/null 2>&1; then
  uv python install 3.12 || die "Could not get Python 3.12 (uv python install 3.12). Ubuntu 22.04:
  sudo add-apt-repository ppa:deadsnakes/ppa && sudo apt-get install -y python3.12 python3.12-venv"
fi
uv venv --allow-existing -p 3.12 "$ENV"
export VIRTUAL_ENV="$ENV"
IDX=(); [ -n "${PYPI_MIRROR:-}" ] && IDX=(--index-url "$PYPI_MIRROR")
NV="${ISAAC62_INDEX:-https://pypi.nvidia.com}"

say "Isaac Sim $SIM_VER + Isaac Lab $LAB_VER (about 15-25 GB the first time)"
installed() { "$ENV/bin/python" - "$1" "$2" <<'PY' 2>/dev/null
import sys, importlib.metadata as m
sys.exit(0 if m.version(sys.argv[1]) == sys.argv[2] else 1)
PY
}
if installed isaacsim "$SIM_VER" && installed isaaclab "$LAB_VER"; then
  echo "ok  isaacsim $SIM_VER, isaaclab $LAB_VER already installed"
else
  # Isaac Lab's own pip install: Isaac Sim 6.2 pins some versions Isaac Lab 3.0 needs newer (urllib3, ...), so Isaac Lab
  # ships uv overrides (wheels/isaac62/uv-overrides.txt, a copy of its tools/wheel_builder/uv-overrides.txt).
  # torch 2.11.0 comes from PyPI (its default Linux build is CUDA 13); download.pytorch.org is not needed.
  COMMON=(--overrides "$ROOT/wheels/isaac62/uv-overrides.txt" --prerelease=if-necessary-or-explicit
          "isaaclab==$LAB_VER" "tinyobjloader==2.0.0rc13")
  OK=0
  if [ "${ISAAC62_EXTSCACHE:-1}" != 0 ]; then
    echo "   from PyPI${PYPI_MIRROR:+ mirror} + $NV (NVIDIA's index: extension caches and a few NVIDIA builds)"
    uv pip install "${IDX[@]}" --extra-index-url "$NV" "isaacsim[all,extscache]==$SIM_VER" "${COMMON[@]}" && OK=1 \
      || warn "Could not install with $NV (blocked network?). Trying PyPI only."
  fi
  if [ "$OK" = 0 ]; then
    # PyPI only: the Kit extension caches (isaacsim-extscache-kit, -kit-sdk on x86_64) and NVIDIA's opencv build
    # (opencv-python-headless-noffmpeg) exist only on pypi.nvidia.com. opencv-python-headless provides the same cv2.
    { cat "$ROOT/wheels/isaac62/uv-overrides.txt"; echo 'opencv-python-headless-noffmpeg; sys_platform == "never"'; } \
      > "$ENV/uv-overrides-pypi.txt"
    COMMON[1]="$ENV/uv-overrides-pypi.txt"
    uv pip install "${IDX[@]}" "isaacsim[all]==$SIM_VER" "isaacsim-extscache-physics==$SIM_VER" \
        "opencv-python-headless>=4.10,<5" "${COMMON[@]}" \
      || die "Isaac Sim 6.2 install failed. Company network: PYPI_MIRROR=https://<mirror>/.../simple and, if the company
 mirrors pypi.nvidia.com, ISAAC62_INDEX=https://<that mirror> bash scripts/setup.sh --isaac62"
    warn "Installed from PyPI only: Isaac Sim downloads the Kit extensions it lacks on its first start (needs NVIDIA's
 extension registry once). With a mirror of pypi.nvidia.com: ISAAC62_INDEX=<mirror> bash scripts/setup.sh --isaac62"
  fi
fi

say "Kit extensions (offline copy instead of NVIDIA's extension registry)"
EXT="$ENV/lib/python3.12/site-packages/isaacsim/extscache"
if installed isaacsim-extscache-kit "$SIM_VER"; then
  echo "ok  extension caches installed"
else
  # Without NVIDIA's index the Kit extensions come from NVIDIA's extension registry on the first start. An Isaac Sim 6.2
  # already on this PC has them: copy its extscache (read only; that install is not changed).
  SRC="${ISAAC62_EXTS_FROM:-}"
  if [ -z "$SRC" ] && [ -x "$ROOT/.venv/bin/python" ]; then
    SRC="$("$ROOT/.venv/bin/python" - "$ROOT" <<'PY' 2>/dev/null || true
import sys
sys.path.insert(0, sys.argv[1] + "/real2sim_gui")
import agent
for py, label in agent.find_isaac_pythons({"isaac_profile": "6.2"}):
    if label.startswith("Isaac Sim 6.2") and "envs/isaac62" not in py:
        print(py)
        break
PY
)"
  fi
  FROM=""
  if [ -n "$SRC" ]; then
    [ -f "$SRC" ] && SRC="$(dirname "$SRC")"
    for d in "$SRC/extscache" "$SRC/../lib/python3.12/site-packages/isaacsim/extscache" \
             "$SRC/lib/python3.12/site-packages/isaacsim/extscache"; do
      [ -d "$d" ] && [ -n "$(ls -A "$d" 2>/dev/null)" ] && { FROM="$(cd "$d" && pwd)"; break; }
    done
  fi
  if [ -n "$FROM" ]; then
    echo "   copying the extensions this environment lacks from $FROM"
    n=0
    for d in "$FROM"/*/; do
      b="$(basename "$d")"
      [ -e "$EXT/$b" ] || { cp -r "$d" "$EXT/$b"; n=$((n + 1)); }
    done
    echo "ok  $n extensions copied into $EXT"
  else
    warn "No Kit extension cache: Isaac Sim 6.2 will download the extensions from NVIDIA's registry on its first start
 (ovextensionsprod.blob.core.windows.net). Where that is blocked, point at an Isaac Sim 6.2 already on this PC:
 ISAAC62_EXTS_FROM=/path/to/isaac-sim-6.2 bash scripts/setup.sh --isaac62"
  fi
fi

say "Packages the Real2Worlds2Real apps import inside Isaac Sim (pinned to what Isaac Sim ships)"
PIN="$ENV/isaac62-pins.txt"
uv pip freeze > "$PIN"
uv pip install "${IDX[@]}" -c "$PIN" scipy trimesh networkx matplotlib scikit-image threadpoolctl tifffile plyfile \
  || warn "Some helper packages did not install; the apps that need them will say which one is missing."

say "isaaclab.sh entry for the upstream launcher (REAL2SIM_ISAACLAB_ROOT=envs/isaac62/isaaclab)"
mkdir -p "$ENV/isaaclab"
cat > "$ENV/isaaclab/isaaclab.sh" <<'SH'
#!/usr/bin/env bash
# Stand-in for Isaac Lab's isaaclab.sh: Isaac Lab 3.0 is pip-installed in envs/isaac62, so `-p script args` only runs
# that environment's Python (written by scripts/setup_isaac62.sh).
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ "${1:-}" = "-p" ] && shift
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
exec "$HERE/../bin/python" "$@"
SH
chmod +x "$ENV/isaaclab/isaaclab.sh"
echo "ok  $ENV/isaaclab/isaaclab.sh"

say "Isaac Sim 6.2 changes on real2worlds2real (patches/real2worlds2real-isaac62.patch)"
if git -C "$ROOT/real2worlds2real" apply -R --check "$PATCH" 2>/dev/null; then
  echo "ok  already applied"
elif git -C "$ROOT/real2worlds2real" apply "$PATCH"; then
  echo "ok  applied (git -C real2worlds2real apply -R ../patches/real2worlds2real-isaac62.patch undoes it)"
else
  warn "The patch does not fit this real2worlds2real version. Robot USD builds then need Isaac Sim 5.1:
 git submodule update real2worlds2real   (back to the pinned version), then run this script again."
fi

"$ENV/bin/python" -c "import importlib.metadata as m; print('isaacsim', m.version('isaacsim'), '| isaaclab', m.version('isaaclab'), '| numpy', m.version('numpy'), '| torch', m.version('torch'))"

if [ "${ISAAC62_CHECK:-1}" != 0 ]; then
  say "Check: Isaac Sim 6.2 starts headless (the first start compiles shaders: several minutes)"
  rm -f "$ENV/.start_ok"
  if timeout 1800 env -u DISPLAY -u WAYLAND_DISPLAY "$ENV/bin/python" "$ROOT/real2sim_gui/tools/isaac62_check.py"; then
    date '+%Y-%m-%d %H:%M' > "$ENV/.start_ok"   # scripts/check.sh reports it
    say "Check: robot USDs with the Isaac Sim 6.2 URDF importer (real2sim/assets/robots/built/)"
    for r in ${ISAAC62_ROBOTS:-rby1 rby1_dg5f}; do
      [ -f "$ROOT/robots/$r/robot.json" ] || continue
      "$ROOT/.venv/bin/python" -c "import sys; sys.path.insert(0, 'real2sim_gui'); import agent; agent.install_robot_spec('$r')" \
        && bash "$ROOT/scripts/run_isaac62.sh" apps/robot_build.py "$r" --force \
        || warn "robot USD build of $r failed (log above). The GUI agent retries it during a run."
    done
  else
    STARTED=0
    warn "Isaac Sim 6.2 did not start (log above).
 - 'Syncing registry index failed' / 'dependency solver failure': Kit extensions are missing and NVIDIA's registry is
   not reachable. Use NVIDIA's index (ISAAC62_INDEX=<mirror of pypi.nvidia.com>) or an Isaac Sim 6.2 already on this
   PC (ISAAC62_EXTS_FROM=/path/to/isaac-sim-6.2), then run: bash scripts/setup.sh --isaac62
 - otherwise check the NVIDIA driver with nvidia-smi."
  fi
fi
if [ "${STARTED:-1}" = 1 ]; then
  say "Isaac Sim 6.2 ready: the GUI uses it (설정 > Isaac Sim 버전). Undo: rm -rf envs/isaac62"
else
  say "Isaac Sim 6.2 is installed in envs/isaac62 but did not start yet (see above). Undo: rm -rf envs/isaac62"
fi
