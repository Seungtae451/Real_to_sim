# Real to Sim GUI 사용자 매뉴얼

실제 환경을 찍은 영상으로 **Isaac Sim에서 돌아가는 시뮬레이션 장면(USD)** 을 만드는 로컬 GUI입니다.
재구성은 [Real2Worlds2Real](https://github.com/real2worlds2real/real2worlds2real) 파이프라인이 하고, 그 파이프라인을 **Claude Code 에이전트**가
입력한 Claude API 키나 Claude 구독(Pro/Max) 로그인으로 실행합니다. 화면의 버튼은 한국어이므로 본문에서 화면에 보이는 이름을 그대로 **굵게** 씁니다.

---

## 목차

1. [한눈에 보기](#1-한눈에-보기)
2. [설치](#2-설치)
3. [실행](#3-실행)
4. [촬영 요령](#4-촬영-요령)
5. [화면 구성](#5-화면-구성)
6. [작업 만들기](#6-작업-만들기)
7. [진행 보기, 추가 지시, 중지](#7-진행-보기-추가-지시-중지)
8. [결과 열기 (Isaac Sim)](#8-결과-열기-isaac-sim)
9. [로봇 (RB-Y1 + DG-5F-M)](#9-로봇-rb-y1--dg-5f-m)
10. [API 키와 비용](#10-api-키와-비용)
11. [파일과 폴더](#11-파일과-폴더)
12. [문제 해결](#12-문제-해결)
13. [자주 묻는 질문](#13-자주-묻는-질문)

---

## 1. 한눈에 보기

| 항목 | 내용 |
|---|---|
| 형태 | 표준 라이브러리만 쓰는 Python 서버 (`real2sim_gui/real2sim_gui.py`) + 브라우저 화면 |
| 주소 | `http://127.0.0.1:7880/` (127.0.0.1에서만 열림) |
| 로봇 | **RB-Y1 + Tesollo DG-5F-M 손**(기본), RB-Y1 기본 그리퍼, Vega, Franka, UR10e, G1. URDF를 넣어 추가 가능 (9장) |
| 입력 | 환경을 찍은 영상(mp4, mov, mkv, webm, avi) 또는 사진 여러 장 + 할 일 설명(한국어 가능) |
| 결과 | `runs/<작업>/output/scene.usdz` (Isaac Sim 5.1에서 File > Open), 미리보기 이미지, 한국어 요약 |
| 재구성 코드 | Real2Worlds2Real (UC Berkeley · UIUC · CMU · NVIDIA, MIT 라이선스), git 서브모듈로 원본 그대로 사용 |
| 에이전트 | Claude Code (`claude -p`), API 키 · 구독 토큰 · 이 PC의 claude 로그인 중 하나로 인증 (10장) |
| 필요한 것 | Linux, NVIDIA RTX GPU, Blender 4.5 LTS, bubblewrap, Isaac Sim 5.1 / Isaac Lab 2.3 (docker 이미지 또는 로컬 설치) |
| 네트워크 | 설치 때, 그리고 실행 중 에이전트가 Anthropic API를 쓸 때 필요 |

기억할 것:

1. **한 작업 = 한 촬영 상태.** 물건 배치가 바뀌었으면 새로 찍고 새 작업을 만드세요.
2. 에이전트는 **질문하지 않고** 스스로 판단합니다. 판단은 `decisions.md`, 막힌 이유는 `BLOCKED.md`에 남습니다.
3. **비용**이 듭니다. 설정의 비용 상한(기본 30달러/실행)을 확인하세요.

---

## 2. 설치

### 2.1 요구 사항

- Linux x86_64 (Ubuntu 22.04 / 24.04 권장), NVIDIA RTX GPU와 드라이버 (Isaac Sim 5.1 요구 사항을 따름. 5.1이 안 뜨면 2.6절의 6.2)
- `git`, `bubblewrap` (`sudo apt-get install -y git bubblewrap`)
- Isaac Sim 실행: Docker + [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html), 또는 로컬 Isaac Lab 2.3, 또는 `--isaac62` (2.6절)
- 디스크: 기본 약 5 GB (+ Isaac 이미지 약 20 GB, 정밀 모드 환경 수십 GB)

### 2.2 설치 명령

```bash
git clone --recursive https://github.com/Seungtae451/Real_to_sim.git
cd Real_to_sim
bash scripts/setup.sh            # 기본: GUI + 호스트 환경 + Claude Code + Blender 4.5
bash scripts/setup.sh --isaac    # Isaac Sim 5.1 / Lab 2.3 docker 이미지 (nvcr.io/nvidia/isaac-lab:2.3.0)
bash scripts/setup.sh --full     # 정밀 모드 환경까지 (약 10~30분, 2.5절)
bash scripts/setup.sh --isaac62  # Isaac Sim 6.2를 이 폴더(envs/isaac62)에만 설치 (5.1이 안 뜨는 PC, 2.6절)
```

옵션: `--no-blender`, `--no-claude`. 환경 변수: `PYPI_MIRROR=...`(사내 PyPI 미러), `SSL_CERT_FILE=...`(사내 인증서), `PYTHON=/usr/bin/python3.12`, `ISAAC_IMAGE=...`.

`setup.sh`는 여러 번 실행해도 됩니다. 마지막에 자체 테스트가 돌고 `selftest passed`가 나오면 GUI는 정상입니다.

그다음 **작업 실행 전 점검**이 돌아서, 작업에 필요한 것 중 빠진 것과 해결 명령을 번호 목록으로 보여 줍니다. Claude 인증, Blender, bubblewrap, GPU, Isaac Sim(5.1 또는 6.2와 6.2 시작 확인), 정밀 모드 패키지와 가중치(MoGe-2, SAM 3, SAM 3D), 미리 빌드된 로봇 USD를 확인합니다. 정밀 모드 환경이 있으면 정밀 모드 기준, 없으면 빠른 모드 기준으로 셉니다. 언제든 따로 실행할 수 있습니다.

```bash
bash scripts/check.sh                 # 정밀 모드 기준 (부족한 것이 있으면 종료 코드 1)
bash scripts/check.sh --route quick   # 빠른 모드 기준
bash scripts/check.sh --fast          # 정밀 모드 패키지 import 검사 생략 (빠름)
```

### 2.3 Isaac Sim을 이미 설치한 경우

docker 대신 GUI 오른쪽 **설정**에서 **Isaac 실행 방식 = local (설치된 Isaac Lab)**, **Isaac Lab 경로**(`isaaclab.sh`가 있는 폴더)를 넣고 **설정 저장**.
결과를 Isaac Sim 창으로 바로 열 때 쓸 Isaac Sim은 GUI가 **자동으로 찾습니다**. 설정의 **Isaac Sim 찾기**를 누르면 찾은 목록이 나오고, 하나를 누르면 그것으로 고정됩니다.
찾는 곳: `~/isaacsim`, `~/isaac-sim*`, Omniverse 런처(`~/.local/share/ov/pkg/isaac-sim-*`), `/isaac-sim`, `/opt/isaac*sim*`, Isaac Lab의 `_isaac_sim`,
`ISAACSIM_PATH` 환경 변수, 그리고 `isaacsim`을 pip로 설치한 conda·venv 환경(`~/miniconda3/envs/*`, `~/.venv` 등). 못 찾으면 `python.sh` 경로를 직접 넣습니다.
**Isaac Sim 켜기**는 빈 화면으로 Isaac Sim을 켜서 제대로 뜨는지 확인할 때 씁니다 (처음에는 1~2분 걸립니다).

### 2.4 업데이트

```bash
cd Real_to_sim
git pull
git submodule update --init --depth 1 real2worlds2real
bash scripts/setup.sh        # 원본 코드가 바뀌었을 때만 필요 (여러 번 실행해도 됨)
```
GUI가 켜져 있었다면 끄고(Ctrl+C) `bash scripts/run_gui.sh`로 다시 켭니다. `runs/`의 작업과 `settings.json` 설정은 그대로 남습니다.

### 2.5 정밀 모드 (선택)

`--full`은 `scripts/setup_recon.sh`로 정밀 모드 환경(torch 2.7, SAM 3D, MoGe 등)을 `real2worlds2real/real2sim/envs/recon`에 만듭니다.
원본 `real2sim/setup/setup_env.sh`와 같은 단계, 같은 버전이지만 **회사망에서 막히기 쉬운 부분은 이 저장소에 미리 빌드해 둔 파일(`wheels/recon/`)을 씁니다.**

- PyPI에 소스로만 있는 패키지(fvcore, iopath, antlr4, pipeline, utils3d, utils3d-moge)와 CUDA 확장(pytorch3d, nvdiffrast), kaolin이 `git clone`으로 같이 내려옵니다.
  그래서 소스 빌드 오류(`prepare_metadata_for_build_wheel failed`)가 나지 않고, **conda와 CUDA 툴킷이 필요 없습니다.**
- CUDA 확장은 RTX 30/40/50 시리즈(sm_86, sm_89, sm_120)용입니다. 다른 GPU면 자동으로 소스 빌드로 넘어가고, 그때만 CUDA 12.8 툴킷이 필요합니다 (아래).
- torch와 나머지 패키지는 회사 미러에서 받습니다. 미러가 PyPI와 PyTorch로 나뉜 경우를 위해 `UV_INDEX_STRATEGY=unsafe-best-match`가 기본으로 켜져 있습니다.
  torch는 GPU용(`2.7.0+cu128`)으로 고정해서 받고, PyTorch 미러는 이 PC의 uv·pip 설정(`~/.config/uv/uv.toml`, `/etc/uv/uv.toml`, `pip.conf`, `UV_*`·`PIP_*` 환경 변수)에서
  `pytorch`가 들어간 주소를 자동으로 찾아 씁니다. 못 찾으면 `TORCH_INDEX=https://<미러>/.../whl/cu128`로 직접 지정합니다.
- SAM 3D 가중치는 Hugging Face에서 접근 승인을 받고 `hf auth login`을 먼저 해야 합니다. 없이 진행하려면 `SAM3D_CHECKPOINTS=0`.

```bash
PYPI_MIRROR=https://<사내 PyPI 미러>/simple bash scripts/setup.sh --full
```

**소스 빌드가 필요할 때만** (다른 GPU, 또는 `R2S_BUILD_CUDA=1`): CUDA 12.8 이상(12.x) 툴킷을 `$CUDA_HOME`, `/usr/local/cuda-12.8`, `/usr/local/cuda`에서 찾습니다.
없으면 NVIDIA apt 저장소로 설치합니다 (22.04는 `ubuntu2204`, 24.04는 `ubuntu2404`). conda는 허용될 때만 쓰고, `R2S_NO_CONDA=1`이면 쓰지 않습니다.

```bash
wget https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2204/x86_64/cuda-keyring_1.1-1_all.deb
sudo dpkg -i cuda-keyring_1.1-1_all.deb
sudo apt-get update && sudo apt-get install -y cuda-toolkit-12-8
```

### 2.6 Isaac Sim 6.2 (5.1이 안 뜨는 PC)

원본 Real2Worlds2Real은 Isaac Sim 5.1 기준입니다. 그런데 NVIDIA 드라이버가 새로우면(예: 595 계열) 5.1의 RTX 렌더러가 켜자마자 죽는 PC가 있습니다.
그런 PC는 드라이버를 바꾸지 않고 **Isaac Sim 6.2를 이 저장소 폴더 안에만** 설치해서 씁니다.

```bash
bash scripts/setup.sh --isaac62          # 회사망: PYPI_MIRROR=https://<미러>/.../simple bash scripts/setup.sh --isaac62
```

- **어디에 설치되나**: `envs/isaac62/` 한 곳에만 들어갑니다 (Python 3.12 uv 환경, Isaac Sim 6.2.0.0 + Isaac Lab 3.0.0 pip 휠).
  `.venv`, conda, 시스템 Python, 이미 설치된 다른 Isaac Sim·Isaac Lab, 드라이버는 건드리지 않습니다. 되돌리려면 `rm -rf envs/isaac62`.
- **받는 곳**: PyPI(또는 `PYPI_MIRROR`)와 NVIDIA 패키지 서버 `pypi.nvidia.com`(또는 `ISAAC62_INDEX=<사내 미러>`). torch는 PyPI의 2.11.0(CUDA 13)을 쓰므로
  `download.pytorch.org`는 필요 없습니다. 용량은 약 15~25 GB입니다.
- **NVIDIA 서버가 막힌 회사망**: PyPI만으로 설치하고, PyPI에 없는 Kit 확장은 **이 PC에 이미 있는 Isaac Sim 6.2에서 복사**합니다 (GUI의 'Isaac Sim 찾기'와 같은 곳을 찾고,
  못 찾으면 `ISAAC62_EXTS_FROM=/path/to/isaac-sim-6.2`로 지정). 기존 설치는 읽기만 하고 바꾸지 않습니다.
  둘 다 없으면 Isaac Sim이 처음 켜질 때 NVIDIA 확장 서버(`ovextensionsprod.blob.core.windows.net`)에서 받으려고 합니다.
- **원본 코드 수정**: `patches/real2worlds2real-isaac62.patch`를 서브모듈에 적용합니다.
  - 로봇 USD 빌드(`apps/robot_build.py`)가 6.x의 새 URDF 임포터를 씁니다. 결과 USD의 구조(링크·조인트 이름, 루트 조인트, 위치 구동)는 5.1과 같게 맞춥니다.
    RB-Y1 URDF의 캡슐 충돌체는 6.x 임포터가 읽지 못해서 원기둥 1개 + 구 2개로 바꿔 넣습니다 (모양은 같습니다).
  - 결과 검사에서 "Isaac Sim 5.1로 돌렸는가"를 보던 부분이 선택한 버전(6.2)을 보도록 바뀝니다. 다른 검사 기준은 그대로입니다.
  - 되돌리기: `git -C real2worlds2real apply -R ../patches/real2worlds2real-isaac62.patch`
- **설치 끝의 점검**: Isaac Sim 6.2를 화면 없이 한 번 켜 보고(처음에는 셰이더 컴파일로 몇 분), `rby1`과 `rby1_dg5f` 로봇 USD를 6.2로 만들어 봅니다.
  `isaac62 check passed`와 `[rby1_dg5f] dofs ...` 줄이 나오면 정상입니다. 건너뛰려면 `ISAAC62_CHECK=0`.
- **GUI에서**: 설정의 **Isaac Sim 버전**이 **자동**이면 `envs/isaac62`가 있을 때 6.2를 씁니다. **5.1**이나 **6.2**로 고정할 수도 있습니다.
  6.2일 때 에이전트는 원본의 6.2 프로필(`REAL2SIM_ISAAC_PROFILE=6.2`, Isaac Lab 3)로 돌고, **Isaac 실행 방식**(docker 등)은 쓰지 않습니다.
  결과 보기용 Isaac Sim도 `envs/isaac62`를 먼저 씁니다.
- **직접 실행**: `bash scripts/run_isaac62.sh apps/robot_build.py rby1_dg5f --force` (원본 `tools/run_isaac.sh`를 6.2 환경으로 실행).
- **6.2에서 안 되는 것**: PhysX 입자 천(cloth) 장면 경로와 NuRec 볼륨 배경은 원본에서도 5.1 전용입니다. 가우시안 배경은 `particle_field`로 갑니다.

---

## 3. 실행

```bash
bash scripts/run_gui.sh                 # http://127.0.0.1:7880/ 이 브라우저에서 열립니다
bash scripts/run_gui.sh --port 7881     # 다른 포트
bash scripts/run_gui.sh --no-browser    # 브라우저를 자동으로 열지 않음
```

### 3.1 원격 서버에서 실행하고 내 PC에서 보기

```bash
# 내 PC에서
ssh -N -L 7880:127.0.0.1:7880 <사용자>@<서버>
# 브라우저로 http://localhost:7880/
```

영상을 화면에 끌어 놓으면 서버로 올라갑니다. 서버에 이미 있는 파일은 경로를 입력해도 됩니다.
GUI를 닫아도 `runs/`의 작업 기록과 결과는 남지만, 실행 중이던 에이전트는 GUI와 함께 멈춥니다 (원격이면 `tmux` 안에서 실행 권장).

---

## 4. 촬영 요령

Real2Worlds2Real 문서(`real2sim/docs/scene/twin_pipeline.md`, `skills/twin-capture`)의 기준을 따릅니다.

- **천천히 한 바퀴** 돌며 찍습니다. 같은 물체가 여러 각도에서 보이도록, 흔들림 없이. 30초~2분이면 충분합니다.
- 촬영하는 동안 **물체를 움직이지 마세요.** 물체를 움직이는 장면(문 열기 등)은 따로 찍어 함께 넣고 **추가 지시**에 설명합니다.
- **크기 기준**이 있어야 실제 크기(미터) 근거가 생깁니다. 없으면 깊이 모델이 추정한 크기를 씁니다. 정밀 모드에서는 작업 화면의 **크기 기준**에서 둘 중 하나를 고릅니다.
  - **ChArUco 보드 (권장)**: [`docs/charuco_board_A4.pdf`](charuco_board_A4.pdf)(9×6칸)를 **A4, 100 % (페이지 맞춤 끄기)**로 인쇄합니다. A3 프린터가 있으면 더 큰 [`docs/charuco_board_A3.pdf`](charuco_board_A3.pdf)(12×9칸)를 A3 100 %로 인쇄해도 됩니다. 크기 기준에서 인쇄한 용지(A4/A3)를 고르세요. A3 파일을 A4에 줄여 인쇄하면 크기가 틀어지므로 안 됩니다. 한 칸이 30 mm인지 자로 확인한 다음, 평평하게 작업대 위에 놓고 찍습니다. 여러 시점에서 보드가 보이게 찍으세요. 방에 같은 로봇이 여러 대 있거나 로봇이 자주 가려지는 경우에도 쓸 수 있습니다.
  - **로봇에 맞춤**: 로봇 모델(URDF)을 영상 속 로봇에 맞춰 크기를 정합니다. 맞출 로봇 **전체(바퀴부터 머리까지)가 가려지지 않은 채 8개 이상의 다른 방향에서** 보여야 합니다. 저장소 규칙상 이 기준은 낮출 수 없습니다.
  - **근사 (재촬영 없이 진행)**: 보드도 없고 로봇 맞춤도 기준을 못 넘을 때 고릅니다. 크기는 먼저 로봇 URDF의 베이스 폭(RB-Y1: 바퀴 포함 0.58 m)을 영상 속 대상 로봇의 베이스와 비교해 정하고(원본 저장소의 `robot_parts` 크기 기준), 대상 로봇의 베이스를 제대로 잴 수 없으면 깊이 모델(MoGe-2, Depth Anything 3)이 추정한 값을 씁니다(`prior`). 둘 다 보드만큼 검증된 값은 아닙니다. 로봇 위치는 영상 속 로봇의 실루엣에서 잡습니다(수 cm 오차 가능). 실루엣 위치가 대상 로봇과 맞지 않으면 멈추지 않고, 같은 로봇 모델을 작업대 앞의 추정 작업 위치에 세웁니다(촬영된 실제 위치는 아님, Isaac Sim에서 옮길 수 있음). 결과 요약에 "크기 검증 안 됨"이라고 적히고, **실제 크기(미터) 근거 필수**는 이 선택에서 적용되지 않습니다. 이미 로봇 맞춤에서 멈춘 작업은 7장의 **찾은 로봇으로 계속** 버튼으로 이어갑니다.
- **같은 종류의 로봇이 한 화면에 두 대 이상** 보이면 어느 것이 대상인지 구분할 수 없어서 로봇 맞춤이 실패합니다. 다른 로봇은 화면 밖으로 옮기거나 천으로 덮으세요. 카트나 바퀴 달린 장비도 로봇으로 잘못 잡힐 수 있으니 치우는 것이 좋습니다.
- **로봇이 찍혀 있어도 됩니다.** GUI에서 그 로봇을 고르면 에이전트가 로봇 모델을 영상에 맞춰 위치·자세를 찾고, 로봇은 물체로 재구성하지 않습니다 (9장).
- 조명은 밝고 고르게. 반짝이는 표면이 하얗게 날아가지 않도록 합니다 (HDR 영상도 됩니다).
- 사진만 있어도 되지만, 여러 각도의 영상이 결과가 가장 좋습니다.

---

## 5. 화면 구성

| 위치 | 내용 |
|---|---|
| 위쪽 | **API 키 / 구독 토큰** 입력 (비우면 claude 로그인), **기억**, **적용**, **확인**(키가 맞는지 Anthropic API에 물어봄), 키 상태, 모델 선택, 알림 |
| 왼쪽 | **작업** 목록 (상태: 대기 / 실행 중 / 완료 / 실패 / 중지됨, 결과가 일부·막힘이면 그렇게 표시), **+ 새 작업** |
| 가운데 | 새 작업 입력 화면, 또는 선택한 작업의 입력 영상 · 미리보기 · 에이전트 진행 기록 · 추가 지시 |
| 오른쪽 | **환경 점검** (초록 = 준비됨, 빨강 = 필요, 노랑 = 정밀 모드/선택), **결과**, **설정** |

환경 점검 항목: Claude Code, Claude 인증, Real2Worlds2Real 코드, 호스트 Python 환경, Blender 4.5, bubblewrap, NVIDIA GPU, Isaac Sim 5.1,
정밀 재구성 환경, 결과 보기용 Isaac Sim. 빨간 항목 밑에 해결 명령이 나옵니다. 설치 후 **다시 확인**을 누르세요.

---

## 6. 작업 만들기

1. **1. 환경 영상**: 영상(또는 사진)을 끌어 놓거나 눌러서 고릅니다. 서버 경로를 입력하고 **추가**해도 됩니다. **보기**로 미리 봅니다
   (iPhone HEVC 등 브라우저가 못 트는 코덱은 화면이 비어 보여도 작업에는 문제없습니다).
2. **2. 만들 시뮬레이션**
   - **로봇이 할 일 / 원하는 결과**: 한국어로 자유롭게. 어떤 물체가 중요한지, 무엇을 빼도 되는지, 열리는 부분(서랍, 문)이 있는지 적으면 좋습니다.
   - **작업 이름**: 폴더 이름에 쓰입니다.
   - **로봇**: RB-Y1 + DG-5F-M 손(기본 선택), RB-Y1 기본 그리퍼, Dexmate Vega 1P + Sharpa 손, Franka Panda, UR10e, Unitree G1, 로봇 없음.
     영상에 로봇이 찍혀 있으면 그 로봇을 고르세요: 에이전트가 이 모델을 영상에 맞춰 위치·자세·크기를 찾고, 로봇을 물체로 재구성하지 않습니다.
     로봇 배치는 정밀 모드에서만 근거가 생깁니다. 새 로봇 추가와 손 장착 방향 조정은 [robots/README.md](../robots/README.md).
   - **결과 범위**: 장면 전체 / 물체 하나.
   - **재구성 방식**: 자동 / 빠른 / 정밀 (README의 "동작 방식" 참고).
   - **실제 크기(미터) 근거 필수**: 켜면 영상 속 크기 기준이 없을 때 "크기 미확인"으로 끝납니다 (추정 크기로 통과시키지 않음).
   - **추가 지시**: 예) "의자는 빼고, 서랍은 열리게 관절로".
3. **시뮬레이션 만들기 시작**. 올린 영상은 작업 폴더로 옮겨지고, 경로로 넣은 원본은 그대로 두고 복사합니다.

---

## 7. 진행 보기, 추가 지시, 중지

- 진행 기록에는 에이전트의 말(회색 상자), 실행한 명령(파란 이름, 누르면 결과가 펼쳐짐), 시스템 알림이 시간 순서로 나옵니다.
- 화면 아래에 상태, 모델, 턴 수, 누적 비용, 토큰이 나옵니다.
- **이어서 실행**: 끝난 작업에 추가 지시를 보내면 **같은 대화**를 이어서 결과를 고칩니다 (Ctrl+Enter).
- **찾은 로봇으로 계속**: 로봇 맞춤 기준(8개 이상 시점, 실루엣 IoU 0.85)을 못 넘어 S1에서 멈춘 작업(BLOCKED.md)을 재촬영 없이 같은 대화로 이어갑니다. 크기 기준이 **근사**로 바뀌어, 크기는 URDF 베이스 폭 비교(안 되면 깊이 모델 추정), 로봇 위치는 영상 속 대상 로봇의 실루엣에서 잡고 나머지 단계(물체, 작업대, 물리 검사, 내보내기)를 끝까지 진행합니다. 실패한 로봇 맞춤 기록은 그대로 남고, 에이전트는 새 세션(파생 세션)에서 다시 만듭니다. 추가 지시 칸에 적은 내용도 함께 보냅니다.
- **다시 시작**: 같은 입력으로 새 대화를 처음부터 시작합니다 (이전 결과 파일은 덮어쓸 수 있음).
- **중지**: 에이전트와 그 아래 프로세스를 멈춥니다 (SIGINT → SIGTERM → SIGKILL). 중지 후에도 **이어서 실행**할 수 있습니다.
- **작업 삭제**는 두 번 눌러야 하고, `runs/<작업>` 폴더 전체를 지웁니다.

---

## 8. 결과 열기 (Isaac Sim)

에이전트가 끝나면 오른쪽 **결과**에 나옵니다.

| 파일 | 내용 |
|---|---|
| `output/scene.usdz` (또는 `scene.usd`, `scene/`) | 검수를 통과한 장면. Isaac Sim 5.1에서 엽니다 |
| `output/previews/*.png` | 장면 미리보기 (가운데 위쪽에 입력 영상과 나란히 표시) |
| `output/summary.md` | 한국어 요약: 만든 물체, 물리 설정, 크기 근거, 추정한 부분, 여는 방법, 한계 |
| `output/decisions.md` | 에이전트가 영상에서 본 것과 판단 기록 |
| `output/delivery.json` | Real2Worlds2Real의 납품 기록 (파일 해시, 검수 기록) |
| `output/BLOCKED.md` | 막혔을 때: 빠진 것, 오류, 해결 명령 |

여는 방법:
- **Isaac Sim에서 열기** 버튼: 설정의 **결과 보기용 Isaac Sim**(비어 있으면 자동으로 찾은 것, 2.3절)으로 `real2sim_gui/tools/open_in_isaac.py`를 실행해 창을 엽니다. 기록은 `runs/<작업>/work/isaac_viewer.log`.
- 직접: Isaac Sim 5.1 → File > Open → `scene.usdz`. 뷰포트 카메라를 `/World/Camera`로 바꾸면 촬영 시점과 같은 화면입니다. **Play**를 누르면 물리가 돌아갑니다.
- 명령줄: `<isaac-sim>/python.sh real2sim_gui/tools/open_in_isaac.py --usd runs/<작업>/output/scene.usdz [--play]`

아직 `output/`에 복사되지 않은 중간 USD도 결과 칸에 "진행 중 결과"로 보입니다.

### 8.1 SSH(MobaXterm)로 접속한 서버에서 보기

GPU 서버에 MobaXterm 같은 SSH로 접속해 쓰면, Isaac Sim 창은 **서버의 모니터**에 뜨거나(서버에 로그인된 화면이 있을 때) 아무 데도 안 뜹니다.
MobaXterm의 X11 전달로는 Isaac Sim의 RTX(Vulkan) 화면이 나오지 않습니다. 대신 Isaac Sim을 서버에서 창 없이 켜고 화면을 내 PC로 **스트리밍**합니다.

**방법 1: WebRTC 스트리밍 (권장, 화질과 속도가 좋음)**

1. 내 PC(MobaXterm을 쓰는 PC)에 NVIDIA의 **Isaac Sim WebRTC Streaming Client**를 한 번 설치합니다.
   [다운로드 페이지](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/download.html#isaac-sim-latest-release)의 Latest Release에 Windows용이 있습니다.
2. 서버에서 (MobaXterm 터미널):
   ```bash
   bash scripts/view_scene.sh runs/<작업>/output/scene.usdz        # 빈 화면: 파일 없이 실행
   ```
   또는 GUI의 **Isaac Sim에서 열기** 버튼. 설정의 **결과 보기 방식**이 **자동**이면 GUI를 SSH 접속에서 켰을 때 스트리밍으로 엽니다.
3. `STREAM READY` 줄이 나오면(처음엔 셰이더 컴파일로 몇 분) 클라이언트의 Server 칸에 스크립트가 알려 준 **서버 주소**(MobaXterm으로 접속한 주소)를 넣고 Connect.
4. 끄기: 스트림 화면에서 File > Exit, 또는 서버 터미널에서 Ctrl+C. 한 번에 한 명만 접속할 수 있습니다.

필요한 것: 내 PC → 서버로 **TCP 49100, UDP 47998**이 열려 있어야 합니다(같은 사내망이면 보통 열려 있음). SSH 터널로는 UDP가 안 넘어가므로 터널 대신 서버 주소로 바로 연결합니다.
기록: GUI 버튼은 `runs/<작업>/work/isaac_viewer.log`, 스크립트는 터미널에 나옵니다.

**방법 2: VNC (UDP가 막혀서 방법 1이 검은 화면이거나 연결이 안 될 때)**

서버에 가상 화면을 만들어 Isaac Sim 창을 띄우고, MobaXterm의 VNC로 봅니다. SSH 연결만 쓰므로 방화벽 영향이 없습니다. 방법 1보다 느립니다.

1. 서버에 VNC 서버가 있어야 합니다(한 번, 관리자 권한): `sudo apt install tigervnc-standalone-server` 또는 `sudo apt install xvfb x11vnc`
2. 서버에서: `bash scripts/view_scene.sh --vnc runs/<작업>/output/scene.usdz`
3. MobaXterm: **Session > VNC**, Remote hostname `localhost`, Port `5901`, **Network settings > Connect through SSH gateway (jump host)**에 지금 SSH로 접속하는 서버 주소와 사용자를 넣고 OK.
   VNC는 서버의 127.0.0.1에서만 열리므로 SSH를 거쳐야만 보입니다.
4. 끄기: Isaac Sim 창을 닫거나 서버 터미널에서 Ctrl+C (VNC 서버도 같이 꺼집니다). 포트를 바꾸려면 `--vnc-port 5902`.

---

## 9. 로봇 (RB-Y1 + DG-5F-M)

### 9.1 들어 있는 로봇 모델

`robots/` 폴더에 이 GUI용으로 추가한 모델이 있고, 로봇 목록 맨 위에 "· 추가된 URDF"로 나옵니다.

| 목록 이름 | 파일 | 내용 |
|---|---|---|
| **RB-Y1 + Tesollo DG-5F-M 손 (양손 교체)** (기본 선택) | `robots/rby1_dg5f/rby1_dg5f.urdf` | RB-Y1 v1.2의 양쪽 그리퍼를 DG-5F-M 오른손·왼손으로 바꾼 모델. 링크 82개, 움직이는 조인트 64개 (몸 24 + 손 20×2) |
| **Rainbow RB-Y1 (기본 그리퍼)** | `robots/rby1/model_v1.2.urdf` | Rainbow Robotics 공식 RB-Y1 model A (v1.0, v1.1 파일도 있음) |

출처: RB-Y1은 [rby1-sdk](https://github.com/RainbowRobotics/rby1-sdk) (Apache-2.0), DG-5F-M은 [dg5f_ros2](https://github.com/tesollodelto/dg5f_ros2) (BSD-3-Clause).
두 모델을 비교한 그림은 `docs/robots_rby1.png`에 있습니다.

### 9.2 로봇이 찍힌 영상 쓰기

1. **로봇**에서 영상 속 로봇(보통 **RB-Y1 + DG-5F-M**)을 고릅니다.
2. **재구성 방식**은 **정밀**(또는 자동)로 둡니다. 로봇의 위치와 자세를 영상에 맞추는 작업은 정밀 모드에서만 근거가 생깁니다. 빠른 모드에서는 로봇을 배경에서 빼는 정도만 합니다.
3. **추가 지시**에 로봇이 어디 있는지 적으면 도움이 됩니다. 예: "영상 속 로봇은 RB-Y1이고 책상 왼쪽에 서 있음".

작업을 시작하면 GUI가 이 로봇의 설정(spec)을 `real2worlds2real/real2sim/configs/robots/<id>.json`에 쓰고, 에이전트에게 URDF 경로를 알려 줍니다.
에이전트는 이 모델로 로봇 위치·자세·크기를 맞추고, 로봇 크기를 장면 전체의 실제 크기(미터) 기준으로도 씁니다.

### 9.3 손 장착 위치 바꾸기

손은 원래 그리퍼가 달리던 툴 플랜지(팔 6번 링크에서 0.1261 m)에, 손가락이 팔 끝 방향을 향하도록 달려 있습니다. 손목 회전 각도는 실제 로봇과 맞는 것을 확인했습니다.
어댑터 플레이트가 있어 손이 더 나와 있다면 두께(m)를 넣어 다시 만듭니다.

```bash
python3 robots/tools/make_rby1_dg5f.py --mount-z 0.01                          # 어댑터 1 cm
python3 robots/tools/make_rby1_dg5f.py --base robots/rby1/model_v1.1.urdf      # 다른 RB-Y1 버전 바탕
python3 robots/tools/make_rby1_dg5f.py --yaw-right 90 --yaw-left 90            # 손을 툴 축으로 돌려 단 경우
```
다시 만든 뒤 GUI를 다시 켜면 반영됩니다. 다른 PC에서도 쓰려면 `git add robots/rby1_dg5f/rby1_dg5f.urdf` 후 커밋해서 올립니다.

### 9.4 다른 로봇 추가하기

1. `robots/<id>/` 폴더를 만들고 URDF와 메시를 넣습니다. 메시 경로는 URDF 기준 상대 경로로 둡니다 (`package://` 경로는 안 됨).
2. `robots/rby1/robot.json`을 복사해 `robot.json`을 만들고 `id`, `label`, `urdf`, spec의 조인트 이름(`ik_joints`, `tcp_link`, `drives`의 `match`)을 바꿉니다.
3. GUI를 다시 켜면 목록에 나옵니다. 자세한 형식은 [robots/README.md](../robots/README.md)를 보세요.

### 9.5 한계

- spec에서 바닥 배치 범위, 드라이브 게인, home 자세(팔꿈치 −90°), 그리퍼 열림 방향은 **추정값**입니다 (`robot.json`의 `_note`). DG-5F-M의 쥐기 설정은 비어 있습니다 (장면 재구성에는 필요 없음).
- 촬영할 때의 관절 각도 파일을 넣는 칸은 아직 없습니다. 영상만 보고 자세를 추정하며, 근거가 부족하면 에이전트가 로봇 배치를 포기하고 그렇게 보고합니다.
- Isaac Sim URDF 임포터로 직접 불러 보는 확인은 아직 못 했습니다. RB-Y1 원본 URDF의 충돌 형상 일부가 `<capsule>`이라 임포터 버전에 따라 경고가 날 수 있습니다.

---

## 10. API 키와 비용

### 10.1 인증 방법 세 가지

API 키가 없어도 됩니다. 위쪽 입력칸에 무엇을 넣느냐에 따라 GUI가 알아서 고릅니다.

| 입력칸 | 인증 | 요금 | 이럴 때 |
|---|---|---|---|
| API 키 `sk-ant-api...` | Console API 키 | 쓴 만큼 API 요금 | 회사/개인 API 계정이 있을 때 |
| 구독 토큰 `sk-ant-oat...` | Claude 구독 (Pro/Max/Team/Enterprise) | 구독 사용량에서 차감 | API 키를 받기 어려울 때, 원격 서버 |
| **비워 둠** | 이 PC의 `claude` 로그인 | 구독 사용량에서 차감 | 이 PC에서 이미 `claude`에 로그인했을 때 |

**구독 토큰 만들기** (아무 PC에서나, 한 번만):

```bash
claude setup-token      # 브라우저로 Claude 계정에 로그인하면 sk-ant-oat... 오래 쓸 수 있는 토큰이 출력됩니다
```

출력된 토큰을 GUI 위쪽 입력칸에 붙여 넣고 **적용** → **확인**.

**이 PC의 로그인을 그대로 쓰기**: GUI를 띄운 PC의 터미널에서 한 번 로그인하고, 입력칸은 비워 둡니다.

```bash
claude auth login       # 원격 서버라면 출력된 주소를 내 PC 브라우저에서 열어 로그인합니다
claude auth status      # "loggedIn": true 이면 준비 완료
```

키 상태에 **Claude 로그인 사용**이 초록으로 나오면 됩니다. **확인** 버튼은 짧은 테스트 호출(Haiku)을 한 번 해서 실제로 되는지 봅니다.

구독으로 돌릴 때 알아 둘 점:

- 장면 하나에 에이전트가 수십 분~수 시간 일하므로 **구독 사용량 한도**에 걸릴 수 있습니다. Max 요금제가 넉넉하고, 한도에 걸리면 실패로 끝나니 나중에 **추가 지시**로 이어 가면 됩니다.
- 화면의 비용은 API 요금으로 환산한 **추정치**이며 실제로 청구되지 않습니다.
- 구독 모드에서는 `--bare`를 쓸 수 없습니다(로그인 정보를 읽지 않음). 구독 토큰은 `--setting-sources project,local`로 내 개인 설정의 훅·플러그인을 막고, 로그인 모드는 로그인이 개인 설정(`~/.claude/settings.json`)에 들어 있을 수 있어 개인 설정을 그대로 읽습니다. 두 모드 모두 `--strict-mcp-config`로 MCP 서버는 막습니다.
- 셸에 `ANTHROPIC_API_KEY`가 남아 있으면 GUI가 그 키를 API 키로 읽습니다. 구독으로 쓰려면 `unset ANTHROPIC_API_KEY` 후 GUI를 다시 띄우세요.

### 10.2 키 보관과 비용 상한

- 키나 토큰은 GUI 서버의 메모리에만 있고, 에이전트에는 환경 변수(`ANTHROPIC_API_KEY` 또는 `CLAUDE_CODE_OAUTH_TOKEN`)로만 전달됩니다. 모든 로그에서 `[API_KEY]`로 가려집니다.
- **기억**을 켜면 `~/.config/real2sim_gui/anthropic_key`(권한 600)에 저장되고 다음 실행 때 자동으로 읽습니다. 끄고 **적용**하면 파일을 지웁니다.
- 셸에 `ANTHROPIC_API_KEY`가 이미 있으면 그 키를 씁니다.
- API 키로 돌릴 때는 `claude --bare`로 실행되어 이 PC의 Claude 로그인, 개인 설정·훅·플러그인·MCP 서버를 쓰지 않고 **입력한 키로만** 인증합니다.
- **비용 상한 (USD)**: 에이전트를 한 번 실행할 때의 최대 API 비용 (`--max-budget-usd`). 0이면 제한 없음. 장면 하나는 모델과 장면 복잡도에 따라 수 달러~수십 달러가 들 수 있습니다.
- 모델: **Claude Code 기본 모델**(권장, `--model`을 넘기지 않아 로그인한 계정이나 회사 설정이 고른 모델을 씀), Opus·Fable·Sonnet·Haiku 최신(별칭), 이름 고정(`claude-opus-5-5` 등). `There is an issue with the selected model` 오류가 나면 계정이나 회사 게이트웨이가 그 모델을 제공하지 않는 것이니 **Claude Code 기본 모델**로 바꾸세요.

---

## 11. 파일과 폴더

```
runs/<날짜-시간-이름>/
├── run.json        요청, 상태, 세션 ID, 비용
├── input/          넣은 영상/사진
├── prompt.md       에이전트에게 준 지시 (추가 지시 포함)
├── stream.jsonl    에이전트 원본 출력 (키 가림)
├── events.jsonl    화면에 보이는 진행 기록
├── harness/        real2sim-harness 작업 폴더 (Blender 모델, 시뮬레이션 기록, 검수 증거)
├── work/           프레임, 임시 스크립트, Isaac 실행 설정, isaac_viewer.log
└── output/         결과 (8장)
settings.json       GUI 설정 (git 제외)
envs/isaac62/       Isaac Sim 6.2 + Isaac Lab 3 전용 환경 (--isaac62, git 제외, 지워도 됨)
docs/charuco_board_A4.pdf, _A3.pdf  크기 기준용 ChArUco 보드 (각 용지에 100 % 인쇄)
patches/            원본 저장소에 적용하는 수정 (real2worlds2real-moge.patch, -robot-fit.patch, -isaac62.patch)
robots/             추가한 로봇 URDF (rby1, dg5f, rby1_dg5f, tools/make_rby1_dg5f.py)
```

에이전트가 실행되는 위치는 `real2worlds2real/`(원본 저장소)이고, 쓸 수 있는 곳은 그 저장소와 작업 폴더입니다.
생성된 Blender 코드는 원본 저장소의 규칙대로 bubblewrap 격리 안에서 실행됩니다.

---

## 12. 문제 해결

| 증상 | 해결 |
|---|---|
| 정밀 모드가 materials 단계에서 "no Poly Haven candidates"로 멈춤 | 재질 텍스처가 없습니다 (회사망에서 Python 다운로드 실패). `bash scripts/setup_assets.sh` (curl로 받기 + 절차 생성 텍스처, 인터넷이 안 되면 `--offline`) 후 **이어서 실행** |
| "Budget exhausted" / 비용 상한에서 멈춤 | 설정의 **비용 상한 (USD)**을 올리거나 0(제한 없음)으로 바꾸고 **이어서 실행**. 상한은 실행 한 번마다 새로 적용됩니다 |
| `Authentication error`, "인증 실패" | 키를 다시 넣고 **확인**. API 키면 콘솔에서 키와 결제 수단을, 구독 토큰이면 `claude setup-token`으로 새로 만들고, 로그인이면 `claude auth login`을 다시 |
| `Not logged in · Please run /login` | GUI를 띄운 **같은 PC, 같은 사용자**의 터미널에서 `claude auth status`와 `claude -p "hi"`를 실행해 보세요. `claude -p`도 같은 오류면 `claude auth login`으로 다시 로그인합니다 (원격 서버면 서버에서). `-p`는 되는데 GUI만 안 되면 셸에 `CLAUDE_CONFIG_DIR`이 있는지 보고, 있다면 그 상태로 GUI를 다시 띄웁니다. 가장 확실한 방법은 `claude setup-token`으로 만든 토큰을 입력칸에 넣는 것입니다 |
| 정밀 모드 설치 중 `libc10_cuda.so: cannot open shared object file` | GPU용이 아닌 torch(CPU 버전)가 설치된 경우입니다. 최신 버전으로 `git pull` 후 `bash scripts/setup.sh --full`을 다시 실행하면 `torch 2.7.0+cu128`로 바꿔 설치합니다. 그래도 안 되면 `TORCH_INDEX=<사내 PyTorch cu128 미러>`를 붙입니다 |
| "인증 정보가 없습니다" | 입력칸이 비었고 이 PC의 `claude`도 로그인되어 있지 않음. 10.1 참고 |
| 구독으로 돌리다 중간에 멈춤 (`rate limit`, `usage limit`) | 구독 사용량 한도. 한도가 풀린 뒤 **추가 지시**로 이어 가기 |
| 에이전트가 바로 `BLOCKED.md`를 쓰고 멈춤 | 오른쪽 환경 점검의 빨간 항목을 해결하고 **다시 시작** |
| Blender 다운로드 실패 | `download.blender.org` 접속 확인 후 `bash scripts/setup.sh`, 또는 Blender 4.5를 직접 설치하고 설정에 경로 입력 |
| bubblewrap 점검 실패 (설치는 됨) | Ubuntu 24.04는 비특권 사용자 네임스페이스가 막혀 있을 수 있습니다: `sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0` |
| Isaac docker 이미지 없음 | `bash scripts/setup.sh --isaac`. nvcr.io 로그인이 필요하면 `docker login nvcr.io` |
| SSH(MobaXterm)로 접속했는데 Isaac Sim 창이 내 PC에 안 뜸 (서버 모니터에 뜸) | 8.1절: `bash scripts/view_scene.sh <장면 파일>` 후 WebRTC Streaming Client로 서버 주소에 연결. 검은 화면이면 `--vnc` |
| Isaac Sim 5.1이 켜지자마자 segfault (RTX 렌더러, 새 드라이버) | 드라이버를 바꾸지 않고 `bash scripts/setup.sh --isaac62`로 6.2를 이 폴더에만 설치 (2.6절). 설정의 **Isaac Sim 버전**이 자동이면 바로 6.2를 씁니다 |
| MoGe-2 가중치를 받을 수 없음 (`Ruicheng/moge-2-vitl-normal`에 README만 있음) | 모델이 `microsoft/moge-2-vitl-normal`로 옮겨졌습니다. `bash scripts/setup.sh --full`을 다시 실행하면 수정이 적용되고 `model.pt`를 미리 받습니다. Hugging Face가 막혀 있으면 브라우저로 `model.pt`를 받아 `real2worlds2real/real2sim/checkpoints/moge-2-vitl-normal/model.pt`에 두거나 `REAL2SIM_MOGE_MODEL=<model.pt 경로>`를 지정하세요 |
| S1(미터 스케일 로봇 배치)에서 로봇 맞춤 기권 (실루엣 IoU가 0.85 미만, 잘 맞는 시점이 8장 미만) | 다시 찍거나 ChArUco 보드를 쓰세요 (4장). 기준을 낮추거나 프레임을 골라 빼서 통과시키는 것은 허용되지 않습니다. 같은 로봇이 또 보이거나 카트가 로봇으로 잡힌 프레임은 에이전트가 원본 이미지 근거로 제외할 수 있지만, 깨끗한 시점이 8장 이상 남아야 합니다 |
| `--isaac62` 설치 중 `pypi.nvidia.com` 접속 실패 | PyPI만으로 다시 시도하므로 그대로 두면 됩니다. 사내에 NVIDIA 패키지 미러가 있으면 `ISAAC62_INDEX=<미러> bash scripts/setup.sh --isaac62` |
| 6.2 점검에서 `Syncing registry index failed`, `dependency solver failure` | Kit 확장이 없고 NVIDIA 확장 서버도 막힌 경우입니다. 이 PC의 Isaac Sim 6.2 폴더를 알려 주세요: `ISAAC62_EXTS_FROM=/path/to/isaac-sim-6.2 bash scripts/setup.sh --isaac62` |
| 환경 점검에 "6.2 패치 미적용" | 서브모듈을 업데이트한 뒤입니다. `bash scripts/setup.sh --isaac62`를 다시 실행 (설치된 부분은 건너뜀) |
| docker가 만든 파일이 root 소유 | 원본 문서의 안내대로 컨테이너 사용자 설정을 맞추거나 `sudo chown -R $USER runs real2worlds2real` |
| `Claude Code(claude 명령)가 없습니다` | `bash scripts/setup.sh`, 또는 `curl -fsSL https://claude.ai/install.sh \| bash` 후 설정의 경로 확인 |
| 회사망에서 패키지 설치 실패 | `PYPI_MIRROR=https://<미러>/.../simple bash scripts/setup.sh`, 인증서는 `SSL_CERT_FILE=...` |
| 로봇 목록에 RB-Y1이 안 보임 | `git pull`로 업데이트했는지 확인 후 GUI를 다시 켜기. `robots/<id>/robot.json`과 URDF 파일이 있어야 목록에 나옴 |
| 결과 장면에 로봇이 물체처럼 만들어짐 | 로봇을 올바르게 골랐는지, 정밀 모드인지 확인하고 추가 지시로 "영상 속 로봇은 RB-Y1, 물체로 만들지 말 것" |
| 비용 상한에 걸려 멈춤 | 설정에서 상한을 올리고 **이어서 실행** |
| 영상 미리보기가 검은 화면 | 브라우저가 코덱(HEVC 등)을 못 트는 경우. 작업에는 문제 없음 |
| GUI를 껐더니 작업이 "중지됨" | 에이전트는 GUI 프로세스의 자식입니다. 원격에서는 `tmux`에서 `run_gui.sh` 실행. **이어서 실행**으로 계속 가능 |

에이전트가 이상하게 동작하면 `runs/<작업>/stream.jsonl`과 `output/decisions.md`를 함께 보내 주세요.

---

## 13. 자주 묻는 질문

**왜 직접 재구성하지 않고 Real2Worlds2Real을 쓰나요?**
영상 → 장면 재구성, 물체 모델링, 물리 검사, Isaac Sim USD 납품까지 이미 검증된 공개 코드가 있어서입니다. GPT-6 Astra 에이전트용으로 만들어졌지만
저장소 문서가 Claude 같은 코딩 에이전트의 직접 실행을 지원합니다 (`real2sim/docs/MODEL_CONNECTION.md`: "The preferred interactive entry uses your existing Codex/Claude conversation").

**OpenAI 키도 필요한가요?**
아니요. Claude 에이전트가 직접 작업하는 경로(`real2sim-harness task ...`)만 쓰고, OpenAI 모델을 부르는 `generate` 명령은 쓰지 않습니다.

**결과를 Isaac Lab 학습에 쓸 수 있나요?**
USD 장면이므로 Isaac Lab 환경에 불러올 수 있습니다. 정책 학습까지 이어지는 Real2Worlds2Real의 2부(policy station)는 이 GUI 범위 밖이며, 필요하면 추가 지시로 요청하거나 원본 문서를 따르세요.

**원본 코드를 업데이트하려면?**
`git -C real2worlds2real fetch --depth 1 origin main && git -C real2worlds2real checkout FETCH_HEAD` 후 `bash scripts/setup.sh`. 프롬프트가 참조하는 문서 경로가 바뀌었는지 확인하세요.
