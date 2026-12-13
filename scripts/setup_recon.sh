#!/usr/bin/env bash
# Metric-reconstruction environment (envs/recon) for 정밀 모드. Called by `bash scripts/setup.sh --full`.
#
# Same steps and pins as upstream real2worlds2real/real2sim/setup/setup_env.sh, but local first, for company networks:
#  - Packages that PyPI only has as source (fvcore, iopath, antlr4, pipeline, utils3d, utils3d-moge) and the CUDA
#    extensions (pytorch3d, nvdiffrast) come prebuilt from wheels/recon/ in this repository, so nothing is compiled
#    and neither conda nor a CUDA toolkit is needed. kaolin is there too (no S3 download).
#  - The CUDA extensions are built for RTX 30 / 40 / 50 (sm_86, sm_89, sm_120). Another GPU, or R2S_BUILD_CUDA=1,
#    builds them from source like upstream; that needs a CUDA 12.8+ toolkit (found in $CUDA_HOME, /usr/local/cuda-12.8,
#    /usr/local/cuda, or installed by conda if allowed; R2S_NO_CONDA=1 never uses conda).
#  - torch and the locked requirements still come from your package index or mirror (uv settings, PYPI_MIRROR).
# Environment:  SAM3D_CHECKPOINTS=0  TORCH_INDEX=<torch cu128 index>  R2S_BUILD_CUDA=1  R2S_NO_CONDA=1  MAX_JOBS=4
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
WH="$ROOT/wheels/recon"
cd "$ROOT/real2worlds2real/real2sim"
R2S="$(pwd)"
die() { printf '\n\033[1;31m%s\033[0m\n' "$*"; exit 1; }
# A package found on one index is otherwise never looked up on the next one (company mirrors split PyPI and PyTorch).
export UV_INDEX_STRATEGY="${UV_INDEX_STRATEGY:-unsafe-best-match}"

echo "== submodules"
git submodule update --init --recursive
python3 setup/configure_sam.py third_party/sam-3d-objects

echo "== uv venv envs/recon (Python 3.11)"
[ -x envs/recon/bin/python ] || uv venv envs/recon --python 3.11
# shellcheck disable=SC1091
source envs/recon/bin/activate

# torch must be the CUDA 12.8 build: the prebuilt pytorch3d / nvdiffrast / kaolin load libc10_cuda.so, which a CPU
# build lacks. Pin the local version (+cu128) so no index can hand out +cpu, and find the PyTorch mirror this machine
# already uses (uv / pip settings and environment), since download.pytorch.org is often blocked on company networks.
torch_indexes() {
  if [ -n "${TORCH_INDEX:-}" ]; then echo "$TORCH_INDEX"; return; fi
  {
    printf '%s\n' "${UV_INDEX:-}" "${UV_EXTRA_INDEX_URL:-}" "${UV_INDEX_URL:-}" "${UV_DEFAULT_INDEX:-}" \
      "${PIP_INDEX_URL:-}" "${PIP_EXTRA_INDEX_URL:-}" "${PYPI_MIRROR:-}"
    cat "${UV_CONFIG_FILE:-/dev/null}" "${XDG_CONFIG_HOME:-$HOME/.config}/uv/uv.toml" /etc/uv/uv.toml \
      "${PIP_CONFIG_FILE:-/dev/null}" "$HOME/.config/pip/pip.conf" "$HOME/.pip/pip.conf" /etc/pip.conf \
      /etc/xdg/pip/pip.conf 2>/dev/null
  } | grep -oE 'https?://[^"'"'"' ,;]+' | grep -i pytorch | sed 's#/*$##' | awk '!seen[$0]++' \
    | awk '{print (index($0, "cu128") ? 0 : 1) "\t" $0}' | sort -s -k1,1 | cut -f2
  echo "https://download.pytorch.org/whl/cu128"
}
TORCH_OK=""
for idx in $(torch_indexes); do
  echo "   torch 2.7.0+cu128 from $idx"
  if uv pip install "torch==2.7.0+cu128" "torchvision==0.22.0+cu128" --index-url "$idx"; then TORCH_OK="$idx"; break; fi
done
[ -n "$TORCH_OK" ] || die "Could not install torch 2.7.0+cu128 from any PyTorch index above.
Give the company PyTorch mirror (cu128) explicitly:  TORCH_INDEX=https://<mirror>/.../whl/cu128 bash scripts/setup.sh --full"
python -c "import torch, sys; v = torch.version.cuda or 'none'; print('torch', torch.__version__, 'CUDA', v); sys.exit(0 if v.startswith('12.8') else 1)" \
  || die "torch is not the CUDA 12.8 build. Set TORCH_INDEX to the company PyTorch cu128 mirror and run again."

echo "== locked requirements (source-only packages from wheels/recon)"
LOCK="$(mktemp)"
# `name @ git+https://...` lines would be fetched and built from git: pin them to the prebuilt wheels instead.
sed -E 's#^pipeline @ git\+.*#pipeline==1.0.0#; s#^utils3d @ git\+.*#utils3d==0.0.2#; s#^utils3d-moge @ git\+.*#utils3d-moge==1.7#' \
  setup/requirements-recon.lock.txt > "$LOCK"
uv pip install -r "$LOCK" --find-links "$WH"
rm -f "$LOCK"

echo "== kaolin 0.18 (wheels/recon)"
uv pip install kaolin==0.18.0 --find-links "$WH" \
  || uv pip install kaolin==0.18.0 --find-links https://nvidia-kaolin.s3.us-east-2.amazonaws.com/torch-2.7.0_cu128.html

echo "== CUDA extensions (pytorch3d, nvdiffrast)"
CAP="$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader 2>/dev/null | head -1 | tr -d ' ' || true)"
BUILD="${R2S_BUILD_CUDA:-0}"
case "$CAP" in
  8.6|8.9|12.0|"") ;;   # in the prebuilt wheels ("" = no GPU visible now: install them anyway)
  *) echo "GPU compute capability $CAP is not in the prebuilt wheels (8.6, 8.9, 12.0): building from source"; BUILD=1 ;;
esac
P3D="$(ls "$WH"/pytorch3d-*-cp311-*.whl 2>/dev/null | head -1 || true)"
NVDR="$(ls "$WH"/nvdiffrast-*-cp311-*.whl 2>/dev/null | head -1 || true)"
if [ "$BUILD" = 0 ] && [ -n "$P3D" ] && [ -n "$NVDR" ]; then
  uv pip install --no-deps "$P3D" "$NVDR"
else
  CUDA_LINK="$R2S/envs/cuda128"
  if [ ! -x "$CUDA_LINK/bin/nvcc" ]; then
    found=""
    for c in "${CUDA_HOME:-}" /usr/local/cuda-12.9 /usr/local/cuda-12.8 /usr/local/cuda; do
      [ -n "$c" ] && [ -x "$c/bin/nvcc" ] || continue
      v="$("$c/bin/nvcc" --version | sed -n 's/.*release \([0-9]*\)\.\([0-9]*\).*/\1 \2/p')"
      major="${v% *}"; minor="${v#* }"
      if [ "${major:-0}" = 12 ] && [ "${minor:-0}" -ge 8 ]; then found="$(cd "$c" && pwd -P)"; break; fi
      echo "CUDA toolkit $c is ${major:-?}.${minor:-?}, need 12.8 or newer 12.x"
    done
    if [ -n "$found" ]; then
      mkdir -p envs && rm -rf "$CUDA_LINK" && ln -s "$found" "$CUDA_LINK"
      echo "Using CUDA toolkit $found"
    elif command -v conda >/dev/null && [ "${R2S_NO_CONDA:-0}" != 1 ]; then
      conda create -y -q -p "$CUDA_LINK" -c nvidia/label/cuda-12.8.1 cuda-toolkit
    else
      . /etc/os-release 2>/dev/null || true
      UB="ubuntu$(echo "${VERSION_ID:-24.04}" | tr -d .)"
      die "Building the CUDA extensions needs the CUDA 12.8 toolkit (nvcc). Install it with apt, then run this again:
  wget https://developer.download.nvidia.com/compute/cuda/repos/$UB/x86_64/cuda-keyring_1.1-1_all.deb
  sudo dpkg -i cuda-keyring_1.1-1_all.deb
  sudo apt-get update && sudo apt-get install -y cuda-toolkit-12-8"
    fi
  fi
  export CUDA_HOME="$CUDA_LINK" PATH="$CUDA_LINK/bin:$PATH"
  export CPATH="$CUDA_LINK/targets/x86_64-linux/include"
  export LIBRARY_PATH="$CUDA_LINK/lib:$CUDA_LINK/targets/x86_64-linux/lib"
  export TORCH_CUDA_ARCH_LIST="${TORCH_CUDA_ARCH_LIST:-${CAP:-12.0}}" FORCE_CUDA=1 MAX_JOBS="${MAX_JOBS:-8}"
  uv pip install --no-build-isolation "git+https://github.com/facebookresearch/pytorch3d.git@75ebeeaea0908c5527e7b1e305fbc7681382db47"
  uv pip install --no-build-isolation "git+https://github.com/NVlabs/nvdiffrast.git@253ac4fcea7de5f396371124af597e6cc957bfae"
fi

echo "== MoGe (editable, without its flex-gemm extension, which inference does not need)"
uv pip install --no-deps -e third_party/MoGe
echo "== calibrated_scene_reconstruction (editable)"
uv pip install --no-deps -e .

echo "== checks"
python - <<'EOF'
import torch
from pytorch3d import _C  # noqa: F401
import nvdiffrast.torch, kaolin, spconv.pytorch, gsplat  # noqa: F401,E401
from moge.model.v2 import MoGeModel  # noqa: F401
from transformers import Sam3Model  # noqa: F401
from diffusers import AutoPipelineForInpainting  # noqa: F401
import calibrated_scene_reconstruction
gpu = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "no GPU visible"
print("torch", torch.__version__, "cuda", torch.cuda.is_available(), gpu,
      "| calibrated_scene_reconstruction", calibrated_scene_reconstruction.__version__)
EOF

echo "== checkpoints"
if [ "${SAM3D_CHECKPOINTS:-1}" = 0 ]; then
  echo "   SAM3D_CHECKPOINTS=0: SAM 3D weights skipped (reconstruction needs them)"
elif [ ! -f third_party/sam-3d-objects/checkpoints/hf/pipeline.yaml ]; then
  hf download --repo-type model --local-dir third_party/sam-3d-objects/checkpoints/hf-download facebook/sam-3d-objects
  mv third_party/sam-3d-objects/checkpoints/hf-download/checkpoints third_party/sam-3d-objects/checkpoints/hf
  rm -rf third_party/sam-3d-objects/checkpoints/hf-download
fi
# MoGe-2 (microsoft/moge-2-vitl-normal, ~1.3 GB): fetched now so a run does not stop on it. The code loads
# checkpoints/moge-2-vitl-normal/model.pt when it exists (patches/real2worlds2real-moge.patch). If Hugging Face is
# unreachable here, download model.pt in a browser and put it at that path, or set REAL2SIM_MOGE_MODEL=<model.pt>.
MOGE_PT=checkpoints/moge-2-vitl-normal/model.pt
if [ -f "$MOGE_PT" ]; then
  echo "   MoGe-2: $R2S/$MOGE_PT"
elif hf download --repo-type model --local-dir checkpoints/moge-2-vitl-normal microsoft/moge-2-vitl-normal model.pt; then
  echo "   MoGe-2: $R2S/$MOGE_PT"
else
  printf '\n\033[1;33m%s\033[0m\n' "MoGe-2 weights could not be downloaded. Get model.pt from
 https://huggingface.co/microsoft/moge-2-vitl-normal/blob/main/model.pt and save it as
 $R2S/$MOGE_PT"
fi
# SAM 3 (gated: request access on huggingface.co/facebook/sam3, then 'hf auth login'). Some steps load it with
# local_files_only, so it has to be in the Hugging Face cache before a run.
if hf download --repo-type model facebook/sam3 >/dev/null; then
  echo "   SAM 3: in the Hugging Face cache"
else
  printf '\n\033[1;33m%s\033[0m\n' "SAM 3 weights could not be downloaded (gated). Request access on
 https://huggingface.co/facebook/sam3, run: real2worlds2real/real2sim/envs/recon/bin/hf auth login
 then run this again (bash scripts/setup.sh --full)."
fi
echo "LaMa, DINOv2 and Depth Anything 3 weights download on first use."
