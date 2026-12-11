# wheels/recon — prebuilt parts of the 정밀 모드 environment

`scripts/setup_recon.sh` (run by `bash scripts/setup.sh --full`) installs these instead of downloading or compiling
them, so the metric environment installs behind company networks with `git clone` alone: no source builds, no conda,
no CUDA toolkit, no S3. All are for Python 3.11 on Linux x86_64, matching the pins of upstream
`real2worlds2real/real2sim/setup/setup_env.sh` and `requirements-recon.lock.txt` (submodule commit 789c25a).

| Wheel | Source | License |
|---|---|---|
| `antlr4_python3_runtime-4.9.3` | PyPI sdist, built with `pip wheel` | BSD-3-Clause |
| `fvcore-0.1.5.post20221221` | PyPI sdist | Apache-2.0 |
| `iopath-0.1.10` | PyPI sdist | MIT |
| `pipeline-1.0.0` | github.com/EasternJournalist/pipeline @ 1c51139 | MIT |
| `utils3d-0.0.2` | github.com/EasternJournalist/utils3d @ 3913c65 | MIT |
| `utils3d_moge-1.7` | github.com/EasternJournalist/utils3d-moge @ 62f09d5 | MIT |
| `kaolin-0.18.0` (cp311) | NVIDIA's build, nvidia-kaolin.s3.us-east-2.amazonaws.com/torch-2.7.0_cu128, unchanged | Apache-2.0 |
| `nvdiffrast-0.4.0` (cp311) | github.com/NVlabs/nvdiffrast @ 253ac4f, CUDA build below | NVIDIA Source Code License (1-Way Commercial) |
| `pytorch3d-0.7.8` (cp311) | github.com/facebookresearch/pytorch3d @ 75ebeea, CUDA build below | BSD-3-Clause |

CUDA builds (`pip wheel --no-deps --no-build-isolation <checkout>`): Python 3.11, torch 2.7.0, setuptools 78.1.0,
CUDA 12.8.1 toolkit (`nvidia/label/cuda-12.8.1` cuda-toolkit, nvcc 12.8.93), `TORCH_CUDA_ARCH_LIST="8.6;8.9;12.0+PTX"`
(RTX 30, RTX 40, RTX 50; PTX for newer). A GPU outside that list makes `setup_recon.sh` build them from source instead
(`R2S_BUILD_CUDA=1` forces that). `SHA256SUMS` lists every file.
