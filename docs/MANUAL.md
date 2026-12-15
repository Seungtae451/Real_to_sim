# Real to Sim GUI 사용자 매뉴얼

실제 환경을 찍은 영상으로 **Isaac Sim에서 돌아가는 시뮬레이션 장면(USD)** 을 만드는 GUI입니다.
장면 재구성은 공개 파이프라인 [Real2Worlds2Real](https://github.com/real2worlds2real/real2worlds2real)이 하고, 그 파이프라인을 **Claude Code 에이전트**가
Claude API 키나 Claude 구독(Pro/Max) 로그인으로 처음부터 끝까지 실행합니다.
이 매뉴얼에서 **굵게** 쓴 이름은 화면에 보이는 버튼·항목 이름 그대로입니다.

---

## 목차

1. [한눈에 보기](#1-한눈에-보기)
2. [설치](#2-설치)
3. [실행](#3-실행)
4. [촬영 요령](#4-촬영-요령)
5. [화면 구성](#5-화면-구성)
6. [작업 만들기](#6-작업-만들기)
7. [진행 보기, 추가 지시, 중지](#7-진행-보기-추가-지시-중지)
8. [결과 보기 (Isaac Sim)](#8-결과-보기-isaac-sim)
9. [로봇 (RB-Y1 + DG-5F-M)](#9-로봇-rb-y1--dg-5f-m)
10. [API 키와 비용](#10-api-키와-비용)
11. [파일과 폴더](#11-파일과-폴더)
12. [문제 해결](#12-문제-해결)
13. [자주 묻는 질문](#13-자주-묻는-질문)

---

## 1. 한눈에 보기

| 항목 | 내용 |
|---|---|
| 주소 | `http://127.0.0.1:7880/` (이 PC에서만 열림. 원격 서버는 SSH 터널로 접속, 3.1절) |
| 입력 | 환경을 찍은 영상(mp4, mov, mkv, webm, avi) 또는 사진 여러 장 + 원하는 것 설명(한국어 가능) |
| 결과 | `runs/<작업>/output/scene.usdz` (Isaac Sim에서 File > Open), 미리보기 이미지, 한국어 요약 |
| 로봇 | **RB-Y1 + Tesollo DG-5F-M 손**(기본), RB-Y1 기본 그리퍼, Vega, Franka, UR10e, G1. URDF를 넣어 추가 가능 (9장) |
| 인증 | Claude API 키, 구독 토큰, 또는 이 PC의 `claude` 로그인 중 하나 (10장) |
| 필요한 것 | Linux x86_64, NVIDIA RTX GPU, Isaac Sim 5.1 또는 6.2. 나머지(Blender 4.5, Claude Code 등)는 설치 스크립트가 받습니다 |
| 네트워크 | 설치할 때, 그리고 실행 중 에이전트가 Claude를 쓸 때 필요 |

기억할 것:

1. **한 작업 = 한 촬영 상태.** 물건 배치가 바뀌었으면 새로 찍고 새 작업을 만드세요.
2. 에이전트는 **질문하지 않고 끝까지** 진행합니다. 막히면 다른 방법으로 우회하고, 한계를 적은 장면이라도 만듭니다. 판단 기록은 `decisions.md`에 남습니다.
   장면 자체를 만들 수 없을 때(필요한 프로그램이 없는 등)만 `BLOCKED.md`에 이유와 해결 명령을 적고 멈춥니다.
3. **비용**이 듭니다. 설정의 **비용 상한 (USD)**(기본 30달러/실행)을 확인하세요.

---

## 2. 설치

### 2.1 요구 사항

- Linux x86_64 (Ubuntu 22.04 / 24.04 권장). Windows·macOS는 지원하지 않습니다.
- NVIDIA RTX GPU와 드라이버
- `git`, `bubblewrap`: `sudo apt-get install -y git bubblewrap`
- Isaac Sim 중 하나 (2.2절 표): Docker + [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)(5.1 이미지), 또는 이 폴더 전용 6.2(`--isaac62`), 또는 이미 설치된 Isaac Lab 2.3
- 디스크: 기본 약 5 GB + Isaac Sim 약 20 GB + 정밀 모드 환경 수십 GB

### 2.2 설치 명령

```bash
git clone --recursive https://github.com/Seungtae451/Real_to_sim.git
cd Real_to_sim
bash scripts/setup.sh            # 기본: GUI + 파이프라인 환경 + Claude Code + Blender 4.5
```

그다음 Isaac Sim을 하나 고릅니다.

| 상황 | 명령 |
|---|---|
| 보통 (Docker 사용 가능) | `bash scripts/setup.sh --isaac` → Isaac Sim 5.1 / Isaac Lab 2.3 docker 이미지 (약 20 GB) |
| Isaac Sim 5.1이 켜지자마자 죽는 PC (새 드라이버) | `bash scripts/setup.sh --isaac62` → Isaac Sim 6.2를 이 폴더에만 설치 (2.6절) |
| Isaac Lab 2.3이 이미 설치된 PC | 설치 없음. GUI 설정에서 지정 (2.4절) |

정밀 모드까지 쓰려면 `--full`을 붙입니다 (2.5절). **6.2를 쓰는 PC는 `--full --isaac62`처럼 같이 붙이세요.** `--full`만 쓰면 5.1 docker 이미지도 받습니다.

```bash
bash scripts/setup.sh --full             # 5.1(docker)을 쓰는 PC
bash scripts/setup.sh --full --isaac62   # 6.2를 쓰는 PC
```

`setup.sh`는 여러 번 실행해도 안전합니다(이미 설치된 부분은 건너뜀). 마지막에 자체 테스트가 돌고 `selftest passed`가 나오면 GUI는 정상입니다.
이어서 **작업 실행 전 점검**이 돌아, 작업에 필요한 것 중 빠진 것과 해결 명령을 번호 목록으로 보여 줍니다. 언제든 따로 실행할 수 있습니다.

```bash
bash scripts/check.sh                 # 정밀 모드 기준 (부족한 것이 있으면 종료 코드 1)
bash scripts/check.sh --route quick   # 빠른 모드 기준
bash scripts/check.sh --fast          # 정밀 모드 패키지 import 검사 생략 (빠름)
```

그 밖의 옵션: `--no-blender`(Blender를 직접 설치한 경우), `--no-claude`(Claude Code를 직접 설치한 경우).

### 2.3 회사망에서 설치하기

사내 PyPI 미러와 회사 인증서를 앞에 붙여 실행합니다. 다른 옵션(`--isaac62`, `--full`)에도 똑같이 붙입니다.

```bash
PYPI_MIRROR=https://<사내 PyPI 미러>/simple SSL_CERT_FILE=/path/to/company-ca.pem bash scripts/setup.sh
```

- **conda는 쓰지 않습니다.** 정밀 모드에 필요한 빌드 파일은 저장소(`wheels/recon/`)에 미리 들어 있어, conda와 CUDA 툴킷 없이 설치됩니다.
- `download.pytorch.org`가 막혀 있어도 됩니다. PyTorch 미러는 이 PC의 uv·pip 설정에서 자동으로 찾고, 못 찾으면 `TORCH_INDEX=https://<미러>/.../whl/cu128`로 지정합니다.
- **회사 프록시 인증서 때문에 Python 다운로드가 실패하는 곳**(오류: `CA cert basic constraints not marked critical`)에서도 장면 재질 텍스처(Poly Haven)는 받아집니다.
  `scripts/setup_assets.sh`가 Python 대신 시스템 인증서를 쓰는 `curl`로 받기 때문입니다. 받지 못한 것은 건너뛰고, 인터넷 없이 만드는 기본 텍스처는 항상 생깁니다.
- Isaac Sim 6.2(`--isaac62`)에서 NVIDIA 패키지 서버가 막힌 경우는 2.6절을 보세요.

### 2.4 Isaac Sim을 이미 설치한 경우

docker 대신 GUI 오른쪽 **설정**에서 **Isaac 실행 방식 = local (설치된 Isaac Lab)**, **Isaac Lab 경로**(`isaaclab.sh`가 있는 폴더)를 넣고 **설정 저장**.

결과를 Isaac Sim 창으로 열 때 쓸 Isaac Sim은 GUI가 **자동으로 찾습니다**. 설정의 **Isaac Sim 찾기**를 누르면 찾은 목록이 나오고, 하나를 누르면 그것으로 고정됩니다.
`~/isaacsim`, `~/isaac-sim*`, Omniverse 런처 설치본, `/isaac-sim`, `/opt/isaac*sim*`, Isaac Lab 안의 Isaac Sim, `ISAACSIM_PATH`, `isaacsim`을 pip로 설치한 가상 환경을 찾습니다.
못 찾으면 **결과 보기용 Isaac Sim** 칸에 `python.sh` 경로를 직접 넣습니다.
**Isaac Sim 켜기**는 빈 화면으로 Isaac Sim을 켜서 제대로 뜨는지 확인할 때 씁니다 (처음에는 1~2분 걸립니다).

### 2.5 정밀 모드 (선택)

정밀 모드는 카메라를 보정해 **미터 단위 장면 + 로봇 배치**까지 만듭니다. `--full`이 그 환경(torch, SAM 3D, MoGe 등)을 `real2worlds2real/real2sim/envs/recon`에 만들고,
장면 재질 텍스처도 받습니다. 약 10~30분 걸립니다.

```bash
bash scripts/setup.sh --full     # 회사망은 2.3절처럼 PYPI_MIRROR=... 를 앞에 붙입니다
```

- **SAM 3 / SAM 3D 가중치**는 Hugging Face에서 각 모델 페이지의 접근 승인을 받고 `hf auth login`을 먼저 해 두어야 받아집니다. 없이 진행하려면 `SAM3D_CHECKPOINTS=0`.
- **MoGe-2 가중치**를 Hugging Face에서 받을 수 없으면 브라우저로 `model.pt`를 받아 `real2worlds2real/real2sim/checkpoints/moge-2-vitl-normal/model.pt`에 두거나, `REAL2SIM_MOGE_MODEL=<model.pt 경로>`를 지정합니다.
- 미리 빌드된 파일은 RTX 30/40/50 시리즈용입니다. 다른 GPU면 자동으로 소스 빌드로 넘어가고, 그때만 CUDA 12.8 툴킷이 필요합니다.

<details>
<summary>CUDA 12.8 툴킷 설치 (소스 빌드가 필요할 때만)</summary>

`$CUDA_HOME`, `/usr/local/cuda-12.8`, `/usr/local/cuda`에서 찾습니다. 없으면 NVIDIA apt 저장소로 설치합니다 (22.04는 `ubuntu2204`, 24.04는 `ubuntu2404`).

```bash
wget https://developer.download.nvidia.com/compute/cuda/repos/ubuntu2204/x86_64/cuda-keyring_1.1-1_all.deb
sudo dpkg -i cuda-keyring_1.1-1_all.deb
sudo apt-get update && sudo apt-get install -y cuda-toolkit-12-8
```

강제로 소스 빌드하려면 `R2S_BUILD_CUDA=1`.
</details>

**재질 텍스처만 다시 받기**: 정밀 모드가 재질(materials) 단계에서 멈추면 아래를 실행하고 **이어서 실행**합니다.

```bash
bash scripts/setup_assets.sh            # 기본 텍스처 생성 + Poly Haven 텍스처를 curl로 받기
bash scripts/setup_assets.sh --offline  # 인터넷 없이 기본 텍스처만
```

### 2.6 Isaac Sim 6.2 (5.1이 안 뜨는 PC)

원본 Real2Worlds2Real은 Isaac Sim 5.1 기준입니다. 그런데 NVIDIA 드라이버가 새로우면(예: 595 계열) 5.1의 렌더러가 켜자마자 죽는 PC가 있습니다.
그런 PC는 드라이버를 바꾸지 않고 **Isaac Sim 6.2를 이 저장소 폴더 안에만** 설치해서 씁니다.

```bash
bash scripts/setup.sh --isaac62
```

- **어디에 설치되나**: `envs/isaac62/` 한 곳에만 들어갑니다 (Isaac Sim 6.2 + Isaac Lab 3, 약 15~25 GB).
  시스템 Python, conda, 이미 설치된 다른 Isaac Sim·Isaac Lab, 드라이버는 건드리지 않습니다. 되돌리려면 `rm -rf envs/isaac62`.
- **설치 끝의 점검**: Isaac Sim 6.2를 화면 없이 한 번 켜 보고(처음에는 셰이더 컴파일로 몇 분), RB-Y1 로봇 모델을 6.2로 만들어 봅니다.
  `isaac62 check passed`가 나오면 정상입니다.
- **GUI에서**: 설정의 **Isaac Sim 버전**이 **자동**이면 `envs/isaac62`가 있을 때 6.2를 씁니다. **5.1**이나 **6.2**로 고정할 수도 있습니다.
  6.2일 때는 **Isaac 실행 방식**(docker 등) 설정을 쓰지 않습니다. 결과 보기용 Isaac Sim도 6.2를 먼저 씁니다.
- **NVIDIA 패키지 서버(`pypi.nvidia.com`)가 막힌 회사망**: 자동으로 PyPI만으로 다시 시도합니다. 사내에 NVIDIA 패키지 미러가 있으면 `ISAAC62_INDEX=<미러>`,
  이 PC에 이미 설치된 Isaac Sim 6.2가 있으면 `ISAAC62_EXTS_FROM=/path/to/isaac-sim-6.2`로 거기서 빠진 확장을 복사합니다 (기존 설치는 읽기만 함).
- **6.2에서 안 되는 것**: 천(cloth) 시뮬레이션 장면과 NuRec 볼륨 배경은 원본에서도 5.1 전용입니다.

<details>
<summary>6.2용으로 원본 코드에 적용하는 수정 (참고)</summary>

`patches/real2worlds2real-isaac62.patch`를 서브모듈에 적용합니다.
로봇 USD 빌드가 6.x의 새 URDF 임포터를 쓰도록 바꾸고(링크·조인트 이름, 구동 설정은 5.1과 같게), 결과 검사의 "Isaac Sim 5.1로 돌렸는가" 항목이 선택한 버전을 보도록 합니다. 다른 검사 기준은 그대로입니다.
직접 실행: `bash scripts/run_isaac62.sh apps/robot_build.py rby1_dg5f --force`.
</details>

### 2.7 업데이트

```bash
cd Real_to_sim
git pull
git submodule update --init --depth 1 real2worlds2real
bash scripts/setup.sh        # 설치 때 붙였던 --full, --isaac62 도 같이 붙입니다
```

GUI가 켜져 있었다면 끄고(Ctrl+C) `bash scripts/run_gui.sh`로 다시 켭니다. `runs/`의 작업과 `settings.json` 설정은 그대로 남습니다.

---

## 3. 실행

```bash
bash scripts/run_gui.sh                 # http://127.0.0.1:7880/ 이 브라우저에서 열립니다
bash scripts/run_gui.sh --port 7881     # 다른 포트
bash scripts/run_gui.sh --no-browser    # 브라우저를 자동으로 열지 않음
```

### 3.1 원격 서버에서 실행하고 내 PC에서 보기

에이전트는 GUI 프로세스 안에서 돌기 때문에, **GUI를 끄거나 SSH가 끊기면 실행 중인 작업도 멈춥니다.** 서버에서는 `tmux` 안에서 켜 두세요.

```bash
# 서버에서
tmux new -s real2sim                      # 다시 붙을 때: tmux attach -t real2sim
bash scripts/run_gui.sh --no-browser

# 내 PC에서 (터널을 열어 둔 채로) 브라우저로 http://localhost:7880/
ssh -N -L 7880:127.0.0.1:7880 <사용자>@<서버 주소>
```

MobaXterm은 **Tunneling** → **New SSH tunnel**에서 Local port forwarding, 내 PC 포트 `7880`, 원격 서버 `127.0.0.1`·`7880`, SSH 서버에 지금 접속하는 서버 주소를 넣어도 같습니다.

영상은 브라우저 화면에 끌어 놓으면 서버로 올라갑니다. 서버에 이미 있는 파일은 경로를 입력해도 됩니다.

---

## 4. 촬영 요령

결과 품질은 촬영이 가장 크게 좌우합니다.

- **천천히 한 바퀴** 돌며 찍습니다. 같은 물체가 여러 각도에서 보이도록, 흔들림 없이. 30초~2분이면 충분합니다.
- 촬영하는 동안 **물체를 움직이지 마세요.** 문 열기처럼 움직이는 장면은 따로 찍어 함께 넣고 **추가 지시**에 설명합니다.
- 조명은 밝고 고르게. 반짝이는 표면이 하얗게 날아가지 않도록 합니다.
- 사진만 있어도 되지만, 여러 각도의 영상이 결과가 가장 좋습니다.

### 4.1 크기 기준 (정밀 모드)

장면을 실제 크기(미터)로 만들려면 영상 속에 크기를 잴 기준이 있어야 합니다. 작업을 만들 때 **크기 기준 (정밀 모드)** 에서 고릅니다.

| 선택 | 준비 | 언제 |
|---|---|---|
| **ChArUco 보드 A4 / A3** (권장, 가장 정확) | [`charuco_board_A4.pdf`](charuco_board_A4.pdf)를 A4에, 또는 [`charuco_board_A3.pdf`](charuco_board_A3.pdf)를 A3에 **100 % (페이지 맞춤 끄기)** 로 인쇄. 한 칸이 30 mm인지 자로 확인하고, 평평하게 작업대 위에 놓은 채 여러 방향에서 보이게 찍습니다 | 새로 찍을 수 있을 때 |
| **로봇 모델을 영상 속 로봇에 맞춤** | 로봇 **전체(바퀴부터 머리까지)가 가려지지 않은 채 8개 이상의 다른 방향**에서 보이게 찍습니다 | 보드가 없고 로봇이 잘 보일 때 |
| **근사** (재촬영 없이) | 없음 | 보드도 없고 로봇도 충분히 보이지 않을 때 |
| **자동** | — | 에이전트가 영상을 보고 위에서 고릅니다 |

- A3 파일을 A4에 줄여 인쇄하면 크기가 틀어집니다. 인쇄한 용지와 같은 항목을 고르세요.
- **근사**는 로봇 모델의 베이스 폭(RB-Y1: 바퀴 포함 0.58 m)을 영상 속 로봇과 비교해 크기를 정하고, 그것도 안 되면 깊이 추정 모델의 값을 씁니다.
  로봇 위치는 영상 속 로봇의 윤곽에서 잡고(수 cm 오차 가능), 그마저 맞지 않으면 작업대 앞의 적당한 위치에 세웁니다(Isaac Sim에서 옮길 수 있음).
  결과 요약에 "크기 검증 안 됨"이라고 적힙니다.
- **같은 종류의 로봇이 한 화면에 두 대 이상** 보이면 어느 것이 대상인지 구분할 수 없어 로봇 맞춤이 실패합니다. 다른 로봇은 화면 밖으로 옮기거나 천으로 덮으세요.
  카트처럼 바퀴 달린 장비도 로봇으로 잘못 잡힐 수 있으니 치우는 것이 좋습니다.
- 로봇 맞춤에서 멈춘 작업은 재촬영 없이 **찾은 로봇으로 계속** 버튼(7장)으로 이어갈 수 있습니다.

---

## 5. 화면 구성

| 위치 | 내용 |
|---|---|
| 위쪽 | **API 키 / 구독 토큰** 입력 (비우면 이 PC의 claude 로그인), **기억**, **적용**, **확인**(실제로 되는지 짧게 호출해 봄), 키 상태, 모델 선택, 알림 |
| 왼쪽 | **작업** 목록 (대기 / 실행 중 / 완료 / 실패 / 중지됨, 결과가 일부·막힘이면 그렇게 표시), **+ 새 작업** |
| 가운데 | 새 작업 입력 화면, 또는 선택한 작업의 입력 영상 · 미리보기 · 에이전트 진행 기록 · 추가 지시 |
| 오른쪽 | **환경 점검** (초록 = 준비됨, 빨강 = 필요, 노랑 = 정밀 모드나 결과 보기에만 필요), **결과**, **설정** |

환경 점검 항목: Claude Code, Claude 인증, Real2Worlds2Real 코드, 호스트 Python 환경, Blender 4.5, bubblewrap, NVIDIA GPU, Isaac Sim(5.1 또는 6.2),
정밀 재구성 환경과 가중치, 장면 재질 텍스처, 결과 보기용 Isaac Sim. 빨간 항목 밑에 해결 명령이 나옵니다. 해결한 뒤 **다시 확인**을 누르세요.

---

## 6. 작업 만들기

1. **1. 환경 영상**: 영상(또는 사진)을 끌어 놓거나 눌러서 고릅니다. 서버에 있는 파일은 경로를 입력하고 **추가**해도 됩니다. **보기**로 미리 봅니다
   (iPhone HEVC 등 브라우저가 못 트는 코덱은 화면이 비어 보여도 작업에는 문제없습니다).
2. **2. 만들 시뮬레이션**
   - **이 환경에서 로봇이 할 일 / 원하는 결과**: 한국어로 자유롭게. 어떤 물체가 중요한지, 무엇을 빼도 되는지, 열리는 부분(서랍, 문)이 있는지 적으면 좋습니다.
     **잡을 물체 없이 환경만** 필요하면 꼭 그렇게 적으세요. 예: "작업대 위에 잡을 물체 없음. 로봇과 작업대, 방만 있는 환경 장면". 적지 않으면 에이전트가 집기 작업을 가정해 결과가 **일부**로 끝날 수 있습니다 (12장).
   - **작업 이름**: 폴더 이름에 쓰입니다.
   - **로봇**: RB-Y1 + DG-5F-M 손(기본), RB-Y1 기본 그리퍼, Dexmate Vega 1P + Sharpa 손, Franka Panda, UR10e, Unitree G1, 로봇 없음.
     영상에 로봇이 찍혀 있으면 그 로봇을 고르세요. 에이전트가 그 모델을 영상에 맞춰 배치하고, 로봇을 물체로 만들지 않습니다 (9장).
   - **결과 범위**: 장면 전체 / 물체 하나.
   - **재구성 방식**:
     - **빠른**: Blender로 물체를 모델링해 바로 쓸 수 있는 장면을 만듭니다. 크기는 추정입니다.
     - **정밀**: 카메라를 보정해 미터 단위 장면을 만들고 로봇을 실제 위치에 배치합니다. `setup.sh --full`이 필요합니다.
     - **자동**: 정밀 모드 환경이 있고 로봇을 골랐으면 정밀, 아니면 빠른.
   - **실제 크기(미터) 근거 필수**: 켜면 영상 속 크기 기준이 없을 때 추정 크기로 통과시키지 않고 "크기 미확인"으로 끝냅니다. 크기 기준이 **근사**이면 적용되지 않습니다.
   - **크기 기준 (정밀 모드)**: 4.1절.
   - **추가 지시 (선택)**: 예) "의자는 빼고, 서랍은 열리게 관절로".
3. **시뮬레이션 만들기 시작**. 올린 영상은 작업 폴더로 옮겨지고, 경로로 넣은 원본은 그대로 두고 복사합니다.

---

## 7. 진행 보기, 추가 지시, 중지

- 진행 기록에는 에이전트의 설명(회색 상자), 실행한 명령(파란 이름, 누르면 결과가 펼쳐짐), 시스템 알림이 시간 순서로 나옵니다.
- 화면 아래에 상태, 모델, 턴 수, 누적 비용, 토큰이 나옵니다.

| 버튼 | 하는 일 |
|---|---|
| **이어서 실행** | 끝나거나 멈춘 작업에 추가 지시를 보내 **같은 대화**를 이어 갑니다 (Ctrl+Enter). 비용 상한, 사용량 한도, 중지 뒤에 이어 갈 때도 이것을 씁니다 |
| **찾은 로봇으로 계속** | 로봇 맞춤 기준을 못 넘어 멈춘 작업을 재촬영 없이 이어 갑니다. 크기 기준이 **근사**(4.1절)로 바뀌고 나머지 단계를 끝까지 진행합니다. 추가 지시 칸의 내용도 함께 보냅니다 |
| **다시 시작** | 같은 입력으로 새 대화를 처음부터 시작합니다 (이전 결과 파일은 덮어쓸 수 있음) |
| **중지** | 에이전트와 그 아래 프로세스를 모두 멈춥니다. 중지 후에도 **이어서 실행**할 수 있습니다 |
| **작업 삭제** | 두 번 눌러야 하고, `runs/<작업>` 폴더 전체를 지웁니다 |

---

## 8. 결과 보기 (Isaac Sim)

에이전트가 끝나면 오른쪽 **결과**에 나옵니다. 작업 목록의 상태는 다음 뜻입니다.

| 상태 | 뜻 |
|---|---|
| **성공** | 장면이 모든 검사를 통과했습니다 |
| **일부** | 장면은 만들었지만 검사 하나 이상을 통과하지 못했거나 근거가 부족합니다. 이유는 `summary.md`에 적혀 있고, `scene.usdz`가 있으면 열어서 쓸 수 있습니다 |
| **막힘** | 장면을 만들 수 없었습니다. `BLOCKED.md`의 해결 명령을 실행한 뒤 **이어서 실행** |

| 파일 | 내용 |
|---|---|
| `output/scene.usdz` (또는 `scene.usd`, `scene/`) | 결과 장면 |
| `output/previews/*.png` | 장면 미리보기 (가운데 위쪽에 입력 영상과 나란히 표시) |
| `output/summary.md` | 한국어 요약: 만든 물체, 물리 설정, 크기 근거, 추정한 부분, 여는 방법, 한계 |
| `output/decisions.md` | 에이전트가 영상에서 본 것과 판단 기록 |
| `output/delivery.json` | 파이프라인의 납품 기록 (검사를 통과한 결과에만 생김) |
| `output/BLOCKED.md` | 막혔을 때: 빠진 것, 오류, 해결 명령 |

아직 `output/`에 복사되지 않은 중간 USD도 결과 칸에 "진행 중 결과"로 보입니다.

여는 방법:

- **Isaac Sim에서 열기** 버튼: 설정의 **결과 보기용 Isaac Sim**(비어 있으면 자동으로 찾은 것)으로 장면을 엽니다. 기록은 `runs/<작업>/work/isaac_viewer.log`.
  설정의 **결과 보기 방식**이 **자동**이면, GUI를 SSH 접속에서 켰을 때 창 대신 스트리밍(8.1절)으로 엽니다.
- 직접: Isaac Sim → File > Open → `scene.usdz`. 뷰포트 카메라를 `/World/Camera`로 바꾸면 촬영 시점과 같은 화면입니다. **Play**를 누르면 물리가 돌아갑니다.

### 8.1 SSH(MobaXterm)로 접속한 서버에서 보기

GPU 서버에 MobaXterm 같은 SSH로 접속해 쓰면, Isaac Sim 창은 **서버의 모니터**에 뜨거나 아무 데도 안 뜹니다.
MobaXterm의 X11 화면 전달로는 Isaac Sim의 RTX 화면이 나오지 않습니다. 대신 Isaac Sim을 서버에서 켜고 화면을 내 PC로 보냅니다.

**방법 1: WebRTC 스트리밍 (권장, 화질과 속도가 좋음)**

1. 내 PC(MobaXterm을 쓰는 PC)에 NVIDIA의 **Isaac Sim WebRTC Streaming Client**를 한 번 설치합니다.
   [다운로드 페이지](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/download.html#isaac-sim-latest-release)의 Latest Release에 Windows용이 있습니다.
2. 서버에서 (MobaXterm 터미널):
   ```bash
   bash scripts/view_scene.sh runs/<작업>/output/scene.usdz      # 파일 없이 실행하면 빈 장면
   ```
   또는 GUI의 **Isaac Sim에서 열기** 버튼 (결과 보기 방식이 자동 또는 원격 보기일 때).
3. 터미널에 `STREAM READY` 줄이 나오면(처음엔 셰이더 컴파일로 몇 분) 클라이언트의 Server 칸에 스크립트가 알려 준 **서버 주소**를 넣고 Connect. 포트는 기본값 그대로 둡니다.
4. 끄기: 스트림 화면에서 File > Exit, 또는 서버 터미널에서 Ctrl+C. 한 번에 한 명만 접속할 수 있습니다.

내 PC에서 서버로 **TCP 49100, UDP 47998** 포트가 열려 있어야 합니다(같은 사내망이면 보통 열려 있음). SSH 터널로는 UDP가 넘어가지 않으므로 터널 없이 서버 주소로 바로 연결합니다.
서버 주소가 다르게 잡히면 `--ip <서버 주소>`로 지정합니다. 물리를 바로 돌리려면 `--play`.

**방법 2: VNC (방법 1이 검은 화면이거나 연결이 안 될 때)**

서버에 가상 화면을 만들어 Isaac Sim 창을 띄우고, MobaXterm의 VNC로 봅니다. SSH 연결만 쓰므로 방화벽 영향이 없지만 방법 1보다 느립니다.

1. 서버에 VNC 서버가 있어야 합니다 (한 번, 관리자 권한): `sudo apt install tigervnc-standalone-server` 또는 `sudo apt install xvfb x11vnc`
2. 서버에서: `bash scripts/view_scene.sh --vnc runs/<작업>/output/scene.usdz`
3. MobaXterm: **Session > VNC**, Remote hostname `localhost`, Port `5901`, **Network settings > Connect through SSH gateway (jump host)** 에 지금 SSH로 접속하는 서버 주소와 사용자를 넣고 OK.
   VNC는 서버 안에서만 열리므로 SSH를 거쳐야만 보입니다.
4. 끄기: Isaac Sim 창을 닫거나 서버 터미널에서 Ctrl+C (VNC 서버도 같이 꺼집니다). 포트를 바꾸려면 `--vnc-port 5902`.

---

## 9. 로봇 (RB-Y1 + DG-5F-M)

### 9.1 들어 있는 로봇 모델

`robots/` 폴더에 이 GUI용으로 추가한 모델이 있고, 로봇 목록 맨 위에 "· 추가된 URDF"로 나옵니다.

| 목록 이름 | 파일 | 내용 |
|---|---|---|
| **RB-Y1 + Tesollo DG-5F-M 손 (양손 교체)** (기본) | `robots/rby1_dg5f/rby1_dg5f.urdf` | RB-Y1 v1.2의 양쪽 그리퍼를 DG-5F-M 오른손·왼손으로 바꾼 모델. 움직이는 조인트 64개 (몸 24 + 손 20×2) |
| **Rainbow RB-Y1 (기본 그리퍼)** | `robots/rby1/model_v1.2.urdf` | Rainbow Robotics 공식 RB-Y1 model A (v1.0, v1.1 파일도 있음) |

두 모델을 비교한 그림은 [`robots_rby1.png`](robots_rby1.png)에 있습니다.

### 9.2 로봇이 찍힌 영상 쓰기

1. **로봇**에서 영상 속 로봇(보통 **RB-Y1 + DG-5F-M**)을 고릅니다.
2. **재구성 방식**은 **정밀**(또는 자동)로 둡니다. 로봇을 실제 위치에 배치하는 것은 정밀 모드에서만 됩니다. 빠른 모드에서는 로봇을 배경에서 빼는 정도만 합니다.
3. 로봇이 크기 기준이 되려면 촬영 조건이 있습니다 (4.1절).
4. **추가 지시**에 로봇이 어디 있는지 적으면 도움이 됩니다. 예: "영상 속 로봇은 RB-Y1이고 책상 왼쪽에 서 있음".

### 9.3 손 장착 위치 바꾸기

손은 원래 그리퍼가 달리던 툴 플랜지에, 손가락이 팔 끝 방향을 향하도록 달려 있습니다. 손목 회전 각도는 실제 로봇과 맞는 것을 확인했습니다.
어댑터 플레이트가 있어 손이 더 나와 있다면 두께(m)를 넣어 다시 만듭니다.

```bash
python3 robots/tools/make_rby1_dg5f.py --mount-z 0.01                          # 어댑터 1 cm
python3 robots/tools/make_rby1_dg5f.py --base robots/rby1/model_v1.1.urdf      # 다른 RB-Y1 버전 바탕
python3 robots/tools/make_rby1_dg5f.py --yaw-right 90 --yaw-left 90            # 손을 툴 축으로 돌려 단 경우
```

다시 만든 뒤 GUI를 다시 켜면 반영됩니다.

### 9.4 다른 로봇 추가하기

1. `robots/<id>/` 폴더를 만들고 URDF와 메시를 넣습니다. 메시 경로는 URDF 기준 상대 경로로 둡니다 (`package://` 경로는 안 됨).
2. `robots/rby1/robot.json`을 복사해 `robot.json`을 만들고 `id`, `label`, `urdf`, 조인트 이름을 바꿉니다.
3. GUI를 다시 켜면 목록에 나옵니다. 자세한 형식은 [robots/README.md](../robots/README.md)를 보세요.

### 9.5 한계

- 로봇 설정의 바닥 배치 범위, 관절 구동 세기, 기본 자세, 그리퍼 열림 방향은 **추정값**입니다 (`robot.json`의 `_note`).
- 촬영할 때의 관절 각도를 입력하는 칸은 아직 없습니다. 영상만 보고 자세를 추정합니다.
- RB-Y1 + DG-5F-M 모델은 Isaac Sim 6.2로 USD를 만들어 URDF와 모양·관절 위치가 같은 것을 확인했습니다. Isaac Sim 5.1 임포터에서는 일부 충돌 형상에 경고가 날 수 있습니다.

---

## 10. API 키와 비용

### 10.1 인증 방법 세 가지

API 키가 없어도 됩니다. 위쪽 입력칸에 무엇을 넣느냐에 따라 GUI가 알아서 고릅니다.

| 입력칸 | 인증 | 요금 | 이럴 때 |
|---|---|---|---|
| API 키 `sk-ant-api...` | Console API 키 | 쓴 만큼 API 요금 | 회사/개인 API 계정이 있을 때 |
| 구독 토큰 `sk-ant-oat...` | Claude 구독 (Pro/Max/Team/Enterprise) | 구독 사용량에서 차감 | API 키를 받기 어려울 때, 원격 서버 |
| **비워 둠** | 이 PC의 `claude` 로그인 | 로그인한 계정 기준 | 이 PC에서 이미 `claude`에 로그인했을 때 (회사 설정 포함) |

**구독 토큰 만들기** (아무 PC에서나, 한 번만):

```bash
claude setup-token      # 브라우저로 Claude 계정에 로그인하면 sk-ant-oat... 토큰이 출력됩니다
```

출력된 토큰을 GUI 위쪽 입력칸에 붙여 넣고 **적용** → **확인**.

**이 PC의 로그인을 그대로 쓰기**: GUI를 띄운 PC(원격이면 서버)의 터미널에서 한 번 로그인하고, 입력칸은 비워 둡니다.

```bash
claude auth login       # 원격 서버라면 출력된 주소를 내 PC 브라우저에서 열어 로그인합니다
claude auth status      # "loggedIn": true 이면 준비 완료
```

키 상태에 **Claude 로그인 사용**이 초록으로 나오면 됩니다. **확인** 버튼은 짧은 테스트 호출을 한 번 해서 실제로 되는지 봅니다.

구독으로 돌릴 때 알아 둘 점:

- 장면 하나에 에이전트가 수십 분~수 시간 일하므로 **구독 사용량 한도**에 걸릴 수 있습니다. 한도에 걸리면 실패로 끝나니, 한도가 풀린 뒤 **이어서 실행**하면 됩니다.
- 화면의 비용은 API 요금으로 환산한 **추정치**이며 구독에서는 실제로 청구되지 않습니다.
- 셸에 `ANTHROPIC_API_KEY`가 남아 있으면 GUI가 그 키를 API 키로 씁니다. 구독으로 쓰려면 `unset ANTHROPIC_API_KEY` 후 GUI를 다시 띄우세요.

### 10.2 키 보관

- 키나 토큰은 GUI 프로세스의 메모리에만 있고, 모든 로그에서 `[API_KEY]`로 가려집니다.
- **기억**을 켜면 `~/.config/real2sim_gui/anthropic_key`(권한 600)에 저장되고 다음 실행 때 자동으로 읽습니다. 끄고 **적용**하면 파일을 지웁니다.
- API 키로 돌릴 때는 이 PC의 Claude 로그인이나 개인 설정(훅, 플러그인, MCP 서버)을 쓰지 않고 **입력한 키로만** 인증합니다.
  로그인으로 돌릴 때는 로그인 정보가 개인 설정에 있을 수 있어 개인 설정을 읽지만, MCP 서버는 어느 경우에도 쓰지 않습니다.

### 10.3 비용 상한과 모델

- **비용 상한 (USD)**: 에이전트를 한 번 실행할 때의 최대 비용입니다. 기본 30달러, 0이면 제한 없음. **이어서 실행**할 때마다 새로 적용됩니다.
  장면 하나는 모델과 장면 복잡도에 따라 수 달러~수십 달러가 들 수 있고, 정밀 모드는 30달러를 넘을 수 있습니다.
- **모델**: **Claude Code 기본 모델**(권장: 로그인한 계정이나 회사 설정에 맞는 모델을 자동으로 씀), Opus·Fable·Sonnet·Haiku 최신, 이름 고정(`claude-opus-5-5` 등).
  `There is an issue with the selected model` 오류가 나면 계정이나 회사 설정이 그 모델을 제공하지 않는 것이니 **Claude Code 기본 모델**로 바꾸세요.

---

## 11. 파일과 폴더

```
runs/<날짜-시간-이름>/        작업 하나
├── run.json                  요청, 상태, 비용
├── input/                    넣은 영상/사진
├── prompt.md                 에이전트에게 준 지시 (추가 지시 포함)
├── stream.jsonl              에이전트 원본 출력 (키 가림) — 문제 보고 때 필요
├── events.jsonl              화면에 보이는 진행 기록
├── harness/                  파이프라인 작업 폴더 (Blender 모델, 시뮬레이션 기록, 검사 증거)
├── work/                     프레임, 임시 파일, isaac_viewer.log
└── output/                   결과 (8장)
settings.json                 GUI 설정 (git에 올라가지 않음)
envs/isaac62/                 Isaac Sim 6.2 전용 환경 (--isaac62, 지워도 됨)
docs/charuco_board_A4.pdf     크기 기준용 ChArUco 보드 (A3용도 있음, 100 %로 인쇄)
patches/                      원본 파이프라인에 설치 때 적용하는 수정
robots/                       추가한 로봇 URDF (rby1, dg5f, rby1_dg5f)
```

에이전트는 `real2worlds2real/`(원본 파이프라인) 폴더에서 실행되고, 그 폴더와 작업 폴더에만 씁니다.
에이전트가 만든 Blender 코드는 bubblewrap 격리 안에서 실행됩니다.

---

## 12. 문제 해결

### 설치

| 증상 | 해결 |
|---|---|
| 패키지 설치 실패 (회사망) | `PYPI_MIRROR=https://<미러>/.../simple SSL_CERT_FILE=/path/ca.pem bash scripts/setup.sh` (2.3절) |
| `CA cert basic constraints not marked critical` 등 인증서 오류 | 회사 프록시 인증서를 Python이 거부하는 경우입니다. `SSL_CERT_FILE`을 붙여 다시 실행하고, 텍스처는 `bash scripts/setup_assets.sh`(curl 사용)로 받습니다 |
| Blender 다운로드 실패 | `download.blender.org` 접속을 확인하고 `bash scripts/setup.sh` 다시 실행. 또는 Blender 4.5를 직접 설치하고 설정의 **Blender** 칸에 경로 입력 |
| `Claude Code(claude 명령)가 없습니다` | `bash scripts/setup.sh`, 또는 `curl -fsSL https://claude.ai/install.sh \| bash` 후 다시 확인 |
| bubblewrap 점검 실패 (설치는 됨) | Ubuntu 24.04가 막고 있는 경우: `sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0` |
| Isaac docker 이미지 없음 | `bash scripts/setup.sh --isaac`. 권한 오류면 `docker login nvcr.io` |
| Isaac Sim 5.1이 켜지자마자 죽음 (segfault, 새 드라이버) | 드라이버를 바꾸지 않고 `bash scripts/setup.sh --isaac62` (2.6절). 설정의 **Isaac Sim 버전**이 자동이면 바로 6.2를 씁니다 |
| `--isaac62` 설치 중 `pypi.nvidia.com` 접속 실패 | 자동으로 PyPI만으로 다시 시도하니 그대로 두면 됩니다. 사내 미러가 있으면 `ISAAC62_INDEX=<미러>` |
| 6.2 점검에서 `Syncing registry index failed`, `dependency solver failure` | 확장 파일을 받을 곳이 없는 경우입니다. 이 PC의 Isaac Sim 6.2 폴더를 지정: `ISAAC62_EXTS_FROM=/path/to/isaac-sim-6.2 bash scripts/setup.sh --isaac62` |
| 환경 점검에 "6.2 패치 미적용" | 업데이트 뒤에 생깁니다. `bash scripts/setup.sh --isaac62` 다시 실행 (설치된 부분은 건너뜀) |
| 정밀 모드 설치 중 `libc10_cuda.so: cannot open shared object file` | GPU용이 아닌 torch가 설치된 경우입니다. `git pull` 후 `bash scripts/setup.sh --full` 다시 실행. 그래도 안 되면 `TORCH_INDEX=<사내 PyTorch cu128 미러>` |
| MoGe-2 가중치를 받을 수 없음 | `bash scripts/setup.sh --full`을 다시 실행. Hugging Face가 막혀 있으면 브라우저로 `model.pt`를 받아 2.5절의 위치에 둡니다 |

### 인증

| 증상 | 해결 |
|---|---|
| "인증 정보가 없습니다" | 입력칸이 비었고 이 PC의 `claude`도 로그인되어 있지 않습니다. 10.1절 |
| `Authentication error`, "인증 실패" | API 키면 콘솔에서 키와 결제 수단을, 구독 토큰이면 `claude setup-token`으로 새로 만들고, 로그인이면 `claude auth login`을 다시 |
| `Not logged in · Please run /login` | GUI를 띄운 **같은 PC, 같은 사용자**의 터미널에서 `claude -p "hi"`를 실행해 보세요. 같은 오류면 `claude auth login`으로 다시 로그인합니다. 가장 확실한 방법은 `claude setup-token`으로 만든 토큰을 입력칸에 넣는 것입니다 |
| `apiKeyHelper` 관련 실패 | 회사 설정의 로그인 도우미가 만료된 경우입니다. 회사 안내대로 다시 인증하고(`claude -p "hi"`가 되는지 확인) **이어서 실행** |
| `There is an issue with the selected model` | 모델을 **Claude Code 기본 모델**로 바꾸기 (10.3절) |
| 중간에 `rate limit`, `usage limit`으로 멈춤 | 구독 사용량 한도입니다. 한도가 풀린 뒤 **이어서 실행** |

### 실행 중

| 증상 | 해결 |
|---|---|
| "Budget exhausted" / 비용 상한에서 멈춤 | 설정의 **비용 상한 (USD)** 을 올리거나 0(제한 없음)으로 바꾸고 **이어서 실행** |
| 정밀 모드가 재질(materials) 단계에서 "no Poly Haven candidates"로 멈춤 | 재질 텍스처가 없습니다. `bash scripts/setup_assets.sh` (인터넷이 안 되면 `--offline`) 후 **이어서 실행** |
| 에이전트가 바로 `BLOCKED.md`를 쓰고 멈춤 | 오른쪽 환경 점검의 빨간 항목을 해결하고 **이어서 실행** 또는 **다시 시작** |
| 로봇 맞춤에서 멈춤 (잘 맞는 시점이 8개 미만, 윤곽이 덜 맞음) | 재촬영 없이 **찾은 로봇으로 계속** (7장). 정확한 크기가 필요하면 ChArUco 보드를 놓고 다시 찍기 (4.1절). 맞춤 기준 자체는 낮출 수 없습니다 |
| 잡을 물체가 없는 장면인데 결과가 **일부**로 끝나고 `delivery.json`이 없음 | 에이전트가 집기 작업을 가정해 작업 검사를 통과하지 못한 경우입니다. `scene.usdz`가 있으면 그대로 열어 써도 됩니다. 깔끔하게 끝내려면 **이어서 실행**에 "잡을 물체가 없는 환경 장면이 맞아. 작업(task)을 선언하지 않은 상태로 작업 검사부터 다시 돌려서 delivery.json과 scene.usdz를 만들어 줘. 물체를 새로 만들지는 마."라고 보냅니다. 다음부터는 처음 설명에 "잡을 물체 없음"을 적으세요 |
| 결과 장면에 로봇이 물체처럼 만들어짐 | 로봇을 올바르게 골랐는지, 정밀 모드인지 확인하고 추가 지시로 "영상 속 로봇은 RB-Y1, 물체로 만들지 말 것" |
| GUI를 껐거나 SSH가 끊겼더니 작업이 "중지됨" | 에이전트는 GUI와 함께 멈춥니다. 서버에서는 `tmux` 안에서 `run_gui.sh`를 실행하세요 (3.1절). **이어서 실행**으로 계속 가능 |
| 로봇 목록에 RB-Y1이 안 보임 | `git pull` 후 GUI를 다시 켜기 |
| 영상 미리보기가 검은 화면 | 브라우저가 코덱(HEVC 등)을 못 트는 경우입니다. 작업에는 문제없습니다 |
| docker가 만든 파일이 root 소유 | `sudo chown -R $USER runs real2worlds2real` |

### 결과 보기

| 증상 | 해결 |
|---|---|
| SSH(MobaXterm)로 접속했는데 Isaac Sim 창이 내 PC에 안 뜸 (서버 모니터에 뜸) | `bash scripts/view_scene.sh <장면 파일>` 후 WebRTC Streaming Client로 서버 주소에 연결 (8.1절) |
| 스트리밍이 검은 화면이거나 연결이 안 됨 | UDP 47998이 막힌 망일 수 있습니다. `bash scripts/view_scene.sh --vnc <장면 파일>` 후 MobaXterm VNC로 보기 |
| "포트 49100이 이미 쓰이고 있습니다" | 다른 스트림이 켜져 있습니다. 그 Isaac Sim을 먼저 끄세요 (File > Exit 또는 Ctrl+C) |
| "VNC 서버가 없습니다" | 관리자에게 `sudo apt install tigervnc-standalone-server`(또는 `xvfb x11vnc`) 설치를 요청 |
| "Isaac Sim을 찾지 못했습니다" | `bash scripts/setup.sh --isaac62`, 또는 설정의 **결과 보기용 Isaac Sim**에 `python.sh` 경로 입력 |

에이전트가 이상하게 동작하면 `runs/<작업>/stream.jsonl`과 `output/decisions.md`를 함께 보내 주세요.

---

## 13. 자주 묻는 질문

**잡을 물체 없이 로봇과 작업 공간만 있는 장면도 되나요?**
됩니다. 작업 설명에 "작업대 위에 잡을 물체 없음, 환경만"이라고 적으세요. 이미 **일부**로 끝난 작업은 12장 "실행 중" 표를 보세요.

**결과가 '일부'인데 써도 되나요?**
`scene.usdz`가 있으면 Isaac Sim에서 열어 쓸 수 있습니다. `summary.md`에 어떤 검사를 통과하지 못했는지, 무엇이 추정인지 적혀 있으니 확인하고 쓰세요.

**왜 직접 재구성하지 않고 Real2Worlds2Real을 쓰나요?**
영상 → 장면 재구성, 물체 모델링, 물리 검사, Isaac Sim USD 납품까지 검증된 공개 코드가 있기 때문입니다. 원래 다른 AI 에이전트용으로 만들어졌지만,
저장소 문서가 Claude 같은 코딩 에이전트가 직접 실행하는 방식을 지원합니다.

**OpenAI 키도 필요한가요?**
아니요. Claude만 씁니다.

**결과를 Isaac Lab 학습에 쓸 수 있나요?**
USD 장면이므로 Isaac Lab 환경에 불러올 수 있습니다. 정책 학습까지 이어지는 원본의 2부(policy station)는 이 GUI 범위 밖이며, 필요하면 원본 문서를 따르세요.

**원본 파이프라인을 최신으로 바꾸려면?**
권장하지 않습니다. 이 저장소가 맞춰 둔 버전(2.7절의 업데이트로 받는 버전)에 맞게 수정(`patches/`)이 만들어져 있어, 다른 버전에서는 적용되지 않을 수 있습니다.
