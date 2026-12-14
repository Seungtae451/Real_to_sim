#!/usr/bin/env bash
# One-time setup (Linux). Safe to re-run.
#
#   git clone --recursive https://github.com/Seungtae451/Real_to_sim.git && cd Real_to_sim
#   bash scripts/setup.sh            # GUI + Real2Worlds2Real host environment + Claude Code + Blender 4.5
#   bash scripts/setup.sh --isaac    # ... and pull the Isaac Sim 5.1 / Isaac Lab 2.3 docker image (~20 GB)
#   bash scripts/setup.sh --full     # ... and the GPU metric-reconstruction environment (envs/recon, ~10-30 min, see scripts/setup_recon.sh)
#   bash scripts/setup.sh --isaac62  # ... and Isaac Sim 6.2 + Isaac Lab 3 in envs/isaac62 only (pip, ~20 GB, see scripts/setup_isaac62.sh)
#
# Options (combine freely): --no-blender  --no-claude  --isaac  --full  --isaac62
# Environment:  PYPI_MIRROR=https://<mirror>/.../simple   SSL_CERT_FILE=/path/ca.pem   PYTHON=/usr/bin/python3.12
#               ISAAC_IMAGE=nvcr.io/nvidia/isaac-lab:2.3.0
# The GUI itself uses only the Python standard library. The Real2Worlds2Real packages (opencv, PyAV, usd-core, scipy)
# come from PyPI or PYPI_MIRROR into .venv only. uv (the environment tool) is in wheels/tools/ for blocked networks.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
R2W="$ROOT/real2worlds2real"
say() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m%s\033[0m\n' "$*"; }
die() { printf '\n\033[1;31m%s\033[0m\n' "$*"; exit 1; }

DO_BLENDER=1; DO_CLAUDE=1; DO_ISAAC=0; DO_FULL=0; DO_ISAAC62=0
for a in "$@"; do
  case "$a" in
    --no-blender) DO_BLENDER=0 ;;
    --no-claude) DO_CLAUDE=0 ;;
    --blender) DO_BLENDER=1 ;;
    --isaac) DO_ISAAC=1 ;;
    --full) DO_FULL=1; [ "$DO_ISAAC62" = 1 ] || DO_ISAAC=1 ;;
    --isaac62) DO_ISAAC62=1; DO_ISAAC=0 ;;
    -h|--help) sed -n '2,15p' "$0"; exit 0 ;;
    *) die "Unknown option: $a (see --help)" ;;
  esac
done

export UV_SYSTEM_CERTS="${UV_SYSTEM_CERTS:-true}"
MIRROR="${PYPI_MIRROR:-}"
[ -n "$MIRROR" ] && { export UV_DEFAULT_INDEX="$MIRROR" PIP_INDEX_URL="$MIRROR"; echo "Using PyPI mirror: $MIRROR"; }
[ -n "${SSL_CERT_FILE:-}" ] && { [ -f "$SSL_CERT_FILE" ] || die "SSL_CERT_FILE=$SSL_CERT_FILE does not exist"; \
  export REQUESTS_CA_BUNDLE="$SSL_CERT_FILE" CURL_CA_BUNDLE="$SSL_CERT_FILE"; }
# A PYTHONPATH from ROS / conda leaks foreign packages into the venv. Ignore it here (run_gui.sh does the same).
if [ -n "${PYTHONPATH:-}" ] || [ -n "${PYTHONHOME:-}" ]; then
  echo "Ignoring PYTHONPATH=${PYTHONPATH:-} PYTHONHOME=${PYTHONHOME:-}"; unset PYTHONPATH PYTHONHOME
fi
ARCH="$(uname -m)"

say "Real2Worlds2Real source (git submodule)"
if [ ! -f "$R2W/AGENTS.md" ]; then
  command -v git >/dev/null || die "git is required:  sudo apt-get install -y git"
  git submodule update --init --depth 1 real2worlds2real \
    || die "Could not fetch real2worlds2real (github.com). Check the network / proxy and run this script again."
fi
echo "ok  real2worlds2real @ $(git -C "$R2W" rev-parse --short HEAD)"
# Fixes on top of the pinned real2worlds2real, applied every time (already applied ones are skipped):
#  - real2worlds2real-moge.patch: MoGe-2 weights moved to microsoft/moge-2-vitl-normal (Ruicheng/... is a README now).
#  - real2worlds2real-robot-fit.patch: visual robot calibration (S1) leaves DG-5F / gripper fingers and wheel spin
#    unestimated, and reads only visible meshes of Isaac Sim 6.x robot USDs (colliders sit beside them).
for P in moge robot-fit; do
  PF="$ROOT/patches/real2worlds2real-$P.patch"
  if git -C "$R2W" apply -R --check "$PF" 2>/dev/null; then
    echo "ok  patches/real2worlds2real-$P.patch already applied"
  elif git -C "$R2W" apply "$PF"; then
    echo "ok  patches/real2worlds2real-$P.patch applied"
  else
    warn "patches/real2worlds2real-$P.patch does not fit this real2worlds2real version."
  fi
done

say "uv (Python environment manager)"
(cd wheels && sha256sum -c --quiet SHA256SUMS) || die "wheels/ is incomplete or corrupted. Run: git pull"
export PATH="$ROOT/.tools/bin:$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null; then
  if [ "$ARCH" = "x86_64" ]; then
    echo "Installing uv from wheels/tools/ (no network) into .tools/bin"
    mkdir -p .tools/bin
    if command -v python3 >/dev/null; then
      python3 - "$ROOT" <<'PY'
import sys, zipfile, glob, os
root = sys.argv[1]
whl = glob.glob(os.path.join(root, "wheels/tools/uv-*.whl"))[0]
with zipfile.ZipFile(whl) as z:
    for name in z.namelist():
        if name.endswith("/scripts/uv"):
            dst = os.path.join(root, ".tools/bin/uv")
            with open(dst, "wb") as f:
                f.write(z.read(name))
            os.chmod(dst, 0o755)
PY
    elif command -v unzip >/dev/null; then
      unzip -o -j -q wheels/tools/uv-*.whl '*/scripts/uv' -d .tools/bin && chmod +x .tools/bin/uv
    else
      die "Need python3 or unzip to unpack uv:  sudo apt-get install -y python3"
    fi
  else
    curl -LsSf --max-time 60 https://astral.sh/uv/install.sh | sh || die "Could not install uv: https://docs.astral.sh/uv/"
  fi
fi
uv --version
uv help 2>/dev/null | grep -q -- --system-certs || export UV_NATIVE_TLS=1  # name in uv < 0.9

say "Python 3.12 environment (.venv)"
PY="${PYTHON:-3.12}"
if [ -z "${PYTHON:-}" ] && ! uv python find 3.12 >/dev/null 2>&1; then
  echo "No Python 3.12 found; uv downloads one (about 30 MB)."
  uv python install 3.12 || die "Could not get Python 3.12.
 - Ubuntu 24.04:  sudo apt-get install -y python3.12
 - Ubuntu 22.04:  sudo add-apt-repository ppa:deadsnakes/ppa && sudo apt-get install -y python3.12
 - or a mirror:   UV_PYTHON_INSTALL_MIRROR=<mirror> bash scripts/setup.sh
 - or Python 3.11:  PYTHON=/usr/bin/python3.11 bash scripts/setup.sh"
fi
uv venv --allow-existing -p "$PY" .venv
VER="$(.venv/bin/python -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
case "$VER" in 3.11|3.12) ;; *) die "Real2Worlds2Real needs Python 3.11 or 3.12 (got $VER). Remove .venv and set PYTHON=...";; esac
echo "venv: .venv (Python $VER)"

say "Real2Worlds2Real host packages (real2sim, policy_development, end_to_end)"
export VIRTUAL_ENV="$ROOT/.venv"
IDX=(); [ -n "$MIRROR" ] && IDX=(--index-url "$MIRROR")
# real2sim editable, as upstream's installation guide asks (its jobs find this checkout's scripts and skills).
uv pip install "${IDX[@]}" -e "$R2W/real2sim[vision,video,simulation,scene,fitting,dev]" \
    "$R2W/policy_development" "$R2W/end_to_end" \
  || die "Package install failed. Company network:  PYPI_MIRROR=https://<mirror>/.../simple bash scripts/setup.sh
 Internal CA:  SSL_CERT_FILE=/path/to/ca-bundle.pem bash scripts/setup.sh"
.venv/bin/real2sim-harness --help >/dev/null && echo "ok  real2sim-harness, calibrated-scene-reconstruction, astra-station, astra-e2e"

if [ "$DO_CLAUDE" = 1 ]; then
  say "Claude Code (the agent the GUI runs)"
  if command -v claude >/dev/null; then
    echo "ok  $(claude --version)  ($(command -v claude))"
  else
    echo "Installing Claude Code with the official installer (into ~/.local/bin)"
    if curl -fsSL --max-time 300 https://claude.ai/install.sh | bash; then
      export PATH="$HOME/.local/bin:$PATH"
    elif command -v npm >/dev/null; then
      warn "Native installer failed; trying npm (needs Node.js 22+)."
      npm install -g @anthropic-ai/claude-code@latest || true
    fi
    command -v claude >/dev/null && echo "ok  $(claude --version)" \
      || warn "Claude Code is not installed. Install it by hand: curl -fsSL https://claude.ai/install.sh | bash
 (or npm install -g @anthropic-ai/claude-code). Then set its path in the GUI settings if it is not on PATH."
  fi
fi

if [ "$DO_BLENDER" = 1 ]; then
  say "Blender 4.5 LTS (official portable build, SHA256 checked; upstream setup/setup_blender.sh)"
  if [ -x "$R2W/real2sim/third_party/blender/current/blender" ]; then
    echo "ok  $("$R2W/real2sim/third_party/blender/current/blender" --background --version 2>/dev/null | head -1)"
  elif [ "$ARCH" != "x86_64" ]; then
    warn "Blender portable builds are x86_64 only here. Install Blender 4.5 yourself and set its path in the GUI."
  else
    bash "$R2W/real2sim/setup/setup_blender.sh" \
      || warn "Blender download failed (download.blender.org). Re-run later, or install Blender 4.5 and set its path in the GUI."
  fi
fi

say "Isaac Sim 5.1 / Isaac Lab 2.3"
IMG="${ISAAC_IMAGE:-nvcr.io/nvidia/isaac-lab:2.3.0}"
if [ "$DO_ISAAC" = 1 ]; then
  if command -v docker >/dev/null; then
    echo "Pulling $IMG (accepting the image's NVIDIA EULA, as the upstream launcher does). About 20 GB the first time."
    docker pull "$IMG" || warn "docker pull failed. Log in to nvcr.io if needed (docker login nvcr.io), then re-run with --isaac."
  else
    warn "docker not found. Install Docker + NVIDIA Container Toolkit, or install Isaac Lab 2.3 locally and choose 'local' in the GUI."
  fi
elif [ "$DO_ISAAC62" = 1 ]; then
  echo "Skipped: this setup installs Isaac Sim 6.2 into envs/isaac62 instead (next step)."
else
  if command -v docker >/dev/null && docker image inspect "$IMG" >/dev/null 2>&1; then
    echo "ok  $IMG"
  else
    echo "Not pulled. The GUI's agent runs physics in Isaac Sim 5.1: bash scripts/setup.sh --isaac  (or set a local Isaac Lab in the GUI)."
    [ -x envs/isaac62/bin/python ] && echo "ok  Isaac Sim 6.2 in envs/isaac62 (used instead of 5.1 when 설정 > Isaac Sim 버전 is 자동 or 6.2)"
  fi
fi

if [ "$DO_ISAAC62" = 1 ]; then
  say "Isaac Sim 6.2 / Isaac Lab 3 in envs/isaac62 (this folder only; see scripts/setup_isaac62.sh)"
  bash scripts/setup_isaac62.sh || warn "Isaac Sim 6.2 setup failed (log above). The GUI can still use Isaac Sim 5.1."
fi

if [ "$DO_FULL" = 1 ]; then
  say "Metric reconstruction environment (envs/recon: torch 2.7, SAM 3D, MoGe ...; prebuilt parts from wheels/recon)"
  echo "SAM 3D weights are gated on Hugging Face: request access and run 'hf auth login' first (or SAM3D_CHECKPOINTS=0)."
  bash scripts/setup_recon.sh || warn "Metric environment setup failed. The quick route still works."
  say "Scene material textures (procedural sets offline + Poly Haven CC0 via curl; scripts/setup_assets.sh)"
  bash scripts/setup_assets.sh || warn "Texture download incomplete. Rerun: bash scripts/setup_assets.sh (or --offline)"
fi

say "Checks"
command -v bwrap >/dev/null && echo "ok  bubblewrap" \
  || warn "bubblewrap missing (the pipeline runs generated Blender code inside it):  sudo apt-get install -y bubblewrap"
if command -v nvidia-smi >/dev/null && nvidia-smi >/dev/null 2>&1; then
  nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader
else
  warn "No NVIDIA GPU / driver found. Isaac Sim needs an RTX GPU; the GUI still starts."
fi
.venv/bin/python real2sim_gui/real2sim_gui.py --selftest

ROUTE=quick
{ [ "$DO_FULL" = 1 ] || [ -x "$R2W/real2sim/envs/recon/bin/python" ]; } && ROUTE=metric
say "작업 실행 전 점검 ($([ "$ROUTE" = metric ] && echo 정밀 모드 || echo 빠른 모드) 기준; 언제든 다시: bash scripts/check.sh)"
if bash scripts/check.sh --route "$ROUTE"; then
  say "Done. Start the GUI with:  bash scripts/run_gui.sh"
else
  say "Installed, but the items listed above are still missing. Fix them, then check again: bash scripts/check.sh"
fi
