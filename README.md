# Real to Sim GUI

> [!TIP]
> **🤖 AI로 바로 설치하기: [AGENTS.md](AGENTS.md) 지원**
> Claude Code 같은 AI 코딩 도구에 아래 한 줄만 붙여 넣으세요. AI가 [AGENTS.md](AGENTS.md)를 읽고 환경(내 PC / 원격 GPU 서버 / 회사망)을 판단해 설치부터 실행 확인까지 스스로 합니다.
>
> ```
> https://github.com/Seungtae451/Real_to_sim/blob/main/AGENTS.md 읽고 그대로 따라서 설치하고 실행해 줘
> ```

**방을 한 바퀴 찍은 영상을 넣으면, Isaac Sim에서 바로 열리는 시뮬레이션 장면(`scene.usdz`)을 만들어 주는 브라우저 도구입니다.**
Claude 에이전트가 물체·작업대·방을 모델링하고 물리 검사까지 끝내고, 사람은 영상을 찍고 결과를 확인하기만 하면 됩니다.

> "실험실 작업대 앞에 RB-Y1을 세워 두고 시뮬레이션해 보고 싶어."
>
> → 작업대 주변을 휴대폰으로 천천히 한 바퀴 찍어 끌어 놓고, 원하는 것을 한국어로 적고 **시뮬레이션 만들기 시작**을 누릅니다.
> 몇 시간 뒤 오른쪽 **결과**에서 미리보기와 요약을 확인하고, `scene.usdz`를 Isaac Sim에서 열면 로봇이 서 있는 실제 크기의 장면이 나옵니다.

![Linux x86_64](https://img.shields.io/badge/Linux-x86__64-333) ![NVIDIA RTX](https://img.shields.io/badge/GPU-NVIDIA_RTX-76b900) ![Isaac Sim 5.1 | 6.2](https://img.shields.io/badge/Isaac_Sim-5.1_%7C_6.2-76b900) ![Claude Code](https://img.shields.io/badge/agent-Claude_Code-d97757) ![local only](https://img.shields.io/badge/GUI-127.0.0.1:7880-2ea44f)

![screen](docs/screen.png)

---

## 이런 분께 필요합니다

- 로봇 학습·검증용 **시뮬레이션 환경을 실제 작업 공간과 똑같이** 만들고 싶은 분
- Blender나 USD를 직접 만지지 않고 **영상만으로** 장면을 얻고 싶은 분
- 공개된 real-to-sim 파이프라인을 써 보고 싶지만 **명령줄 설정에 시간을 쓰기 싫은** 분
- RB-Y1(+ DG-5F-M 손) 같은 **우리 로봇을 장면 안에 실제 위치로** 넣어야 하는 분

## 무엇을 해 주나요

| | |
|---|---|
| 🎥 **영상 → 시뮬레이션 장면** | 영상(또는 사진 여러 장)을 끌어 놓으면 물체, 작업대, 방을 편집 가능한 모델로 만들고 Isaac Sim(PhysX)에서 물리 검사를 거친 `scene.usdz`를 줍니다. |
| 🤖 **에이전트가 끝까지 진행** | Claude Code 에이전트가 공개 파이프라인 [Real2Worlds2Real](https://github.com/real2worlds2real/real2worlds2real)을 처음부터 끝까지 돌립니다. 중간에 질문하지 않고, 막히면 다른 방법으로 우회해 한계를 적은 장면이라도 끝까지 만듭니다. |
| 👀 **진행 상황이 실시간으로** | 에이전트의 설명과 실행한 명령이 화면에 흐릅니다. 턴 수, 토큰, 누적 비용도 함께 보입니다. |
| 💬 **말로 고치기** | 결과를 보고 "서랍을 열리게 해 줘", "컵을 하나 더 놓아 줘"처럼 추가 지시를 보내면 같은 에이전트가 이어서 고칩니다. |
| 🦾 **우리 로봇 그대로** | **Rainbow RB-Y1**과 **RB-Y1 + Tesollo DG-5F-M 양손** 모델이 들어 있습니다. 영상에 로봇이 찍혀 있으면 그 모델로 위치와 크기를 맞춥니다. URDF를 넣으면 다른 로봇도 추가됩니다. |
| 📏 **빠른 모드 / 정밀 모드** | **빠른 모드**는 바로 쓸 수 있는 장면을, **정밀 모드**는 카메라를 보정해 **미터 단위 장면 + 로봇 배치**까지 만듭니다. 인쇄용 ChArUco 보드(A4/A3)로 실제 크기를 맞출 수 있습니다. |
| 🖥️ **원격 GPU 서버에서도** | MobaXterm 같은 SSH로 접속한 서버에서 써도 됩니다. GUI는 SSH 터널로, Isaac Sim 화면은 WebRTC 스트리밍이나 VNC로 내 PC에서 봅니다. |
| 🏢 **회사망에서도 설치** | conda 없이 설치되고, 사내 PyPI 미러를 쓸 수 있습니다. 회사 프록시 인증서 때문에 Python 다운로드가 막혀도 재질 텍스처는 `curl`로 받습니다. |
| 🩺 **환경 점검 내장** | 필요한 것이 준비됐는지 화면에서 초록/빨강으로 보여 주고, 빨간 항목에는 해결 명령을 같이 적어 줍니다. |
| 💰 **비용 상한** | 실행 한 번당 비용 상한(기본 30달러)을 넘으면 멈춥니다. API 키 대신 Claude 구독(Pro/Max) 로그인으로도 돌릴 수 있습니다. |

## 작업 흐름

```
 촬영하기               영상 넣기              에이전트가 진행              결과 확인 · 다듬기
 작업대 주변을   ──▶   끌어 놓고 할 일을  ──▶  물체 모델링 → 물리 검사  ──▶  미리보기 · 요약 확인
 천천히 한 바퀴        적고 시작              → 장면 조립 (수십 분~수 시간)  추가 지시로 고치기
 (ChArUco 보드)                                                         ──▶ scene.usdz (Isaac Sim)
```

촬영 요령은 [매뉴얼 4장](docs/MANUAL.md#4-촬영-요령)에 있습니다. 결과 품질은 촬영이 가장 크게 좌우합니다.

## 빠른 시작

필요한 것: Linux x86_64 (Ubuntu 22.04 / 24.04), NVIDIA RTX GPU, 디스크 약 30 GB 이상, Claude API 키 또는 Claude 구독 계정.

```bash
sudo apt-get install -y git bubblewrap
git clone --recursive https://github.com/Seungtae451/Real_to_sim.git && cd Real_to_sim
bash scripts/setup.sh                # 기본 설치. 끝에 "selftest passed"와 환경 점검 결과
bash scripts/setup.sh --isaac        # Isaac Sim 5.1 (docker). 5.1이 안 뜨는 PC는 --isaac62
bash scripts/run_gui.sh
```

브라우저에서 `http://127.0.0.1:7880/`이 열립니다. 위쪽에 API 키나 구독 토큰(`claude setup-token`)을 넣고 **적용** → **확인**한 뒤,
영상을 끌어 놓고 **시뮬레이션 만들기 시작**을 누르세요. 이 PC에서 `claude auth login`으로 로그인해 두었다면 입력칸은 비워 둡니다.

회사망에서는 사내 미러와 인증서를 앞에 붙입니다.

```bash
PYPI_MIRROR=https://<사내 미러>/.../simple SSL_CERT_FILE=/path/ca.pem bash scripts/setup.sh
```

GPU 서버에서 실행하고 내 PC에서 볼 때:

```bash
tmux new -s real2sim                                  # 서버: SSH가 끊겨도 작업이 계속 돌도록 tmux 안에서
bash scripts/run_gui.sh --no-browser                  # 서버
ssh -N -L 7880:127.0.0.1:7880 <사용자>@<GPU서버>      # 내 PC, 그 다음 http://localhost:7880/
```

## 설치 옵션

`setup.sh`는 여러 번 실행해도 안전하고, 이미 설치된 부분은 건너뜁니다. 옵션은 함께 붙일 수 있습니다.

| 옵션 | 설명 |
|---|---|
| (없음) | GUI, 파이프라인 Python 환경, Claude Code, Blender 4.5 |
| `--isaac` | Isaac Sim 5.1 / Isaac Lab 2.3 docker 이미지 (약 20 GB, Docker + NVIDIA Container Toolkit 필요) |
| `--isaac62` | Isaac Sim 6.2를 이 폴더(`envs/isaac62`)에만 설치. 새 드라이버에서 5.1이 켜지자마자 죽는 PC용. 다른 설치와 섞이지 않습니다 ([매뉴얼 2.6](docs/MANUAL.md#26-isaac-sim-62-51이-안-뜨는-pc)) |
| `--full` | 정밀 모드 환경 + 장면 재질 텍스처 (약 10~30분, conda 불필요). 6.2를 쓰는 PC는 `--full --isaac62` ([매뉴얼 2.5](docs/MANUAL.md#25-정밀-모드-선택)) |
| `--no-blender`, `--no-claude` | Blender나 Claude Code를 직접 설치한 경우 건너뛰기 |

Isaac Lab 2.3이 이미 있으면 설치 없이 GUI **설정**에서 **Isaac 실행 방식 = local**과 **Isaac Lab 경로**만 넣습니다.
회사망 설치(미러, 인증서, NVIDIA 서버가 막힌 경우)는 [매뉴얼 2.3](docs/MANUAL.md#23-회사망에서-설치하기)에 있습니다.

## 자주 쓰는 명령

| 명령 | 설명 |
|---|---|
| `bash scripts/run_gui.sh` | GUI 실행. `--port 7881`(포트 변경), `--no-browser`(브라우저 자동 열기 끄기) |
| `bash scripts/check.sh` | 작업 전 점검: 빠진 것과 해결 명령을 번호 목록으로. `--route quick`(빠른 모드 기준), `--fast`(빠르게) |
| `bash scripts/view_scene.sh <scene.usdz>` | SSH로 접속한 서버에서 결과를 Isaac Sim WebRTC 스트리밍으로 보기. `--vnc`(UDP가 막혔을 때), `--play`(물리 바로 실행) |
| `bash scripts/setup_assets.sh` | 장면 재질 텍스처 다시 받기 (`curl` 사용). `--offline`이면 인터넷 없이 기본 텍스처만 |

## 결과를 Isaac Sim에서 보기

결과는 `runs/<작업>/output/`에 생깁니다.

| 파일 | 내용 |
|---|---|
| `scene.usdz` | 결과 장면. Isaac Sim에서 File > Open, 카메라를 `/World/Camera`로 바꾸면 촬영 시점, **Play**로 물리 실행 |
| `previews/*.png` | 장면 미리보기 (화면에서 입력 영상과 나란히 표시) |
| `summary.md` | 한국어 요약: 만든 물체, 크기 근거, 추정한 부분, 한계 |
| `BLOCKED.md` | 장면을 만들 수 없었을 때: 이유와 해결 명령 |

- **내 PC에서 돌렸다면**: 결과 칸의 **Isaac Sim에서 열기**.
- **SSH(MobaXterm)로 접속한 서버라면**: X11 화면 전달로는 Isaac Sim이 나오지 않습니다. 서버에서 `bash scripts/view_scene.sh runs/<작업>/output/scene.usdz`를 실행하고,
  내 PC의 **Isaac Sim WebRTC Streaming Client**에서 스크립트가 알려 준 서버 주소로 Connect합니다. 검은 화면이면 `--vnc`를 붙여 MobaXterm의 VNC로 봅니다.
  자세한 순서는 [매뉴얼 8.1](docs/MANUAL.md#81-sshmobaxterm로-접속한-서버에서-보기).

작업 목록의 상태는 **성공**(모든 검사 통과), **일부**(장면은 있지만 통과하지 못한 검사가 있음, 이유는 `summary.md`), **막힘**(장면 없음, `BLOCKED.md` 참고)입니다.

## 고치기와 이어 가기

- **이어서 실행**: 결과를 보고 추가 지시를 보내면 같은 대화를 이어서 고칩니다. 비용 상한이나 구독 사용량 한도로 멈춘 작업도 이것으로 이어 갑니다.
- **찾은 로봇으로 계속**: 로봇이 충분히 찍히지 않아 크기 맞춤에서 멈춘 작업을 재촬영 없이 끝까지 진행합니다 (크기는 근사, 요약에 표시).
- **다시 시작**: 같은 입력으로 처음부터 새로 만듭니다.
- **잡을 물체 없이 환경만** 필요하면 처음 설명에 "작업대 위에 잡을 물체 없음"이라고 적으세요. 적지 않으면 결과가 **일부**로 끝날 수 있습니다.

자세한 내용은 [매뉴얼 7장](docs/MANUAL.md#7-진행-보기-추가-지시-중지), 문제가 생기면 [매뉴얼 12장](docs/MANUAL.md#12-문제-해결).

## 알아 두세요

- **비용**: API 키로 돌리면 그 계정에 요금이 청구되고, 구독 로그인이면 구독 사용량에서 차감됩니다. 장면 하나에 보통 수십 분~수 시간 걸립니다.
- **실제 크기**: 영상 속에 크기 기준(인쇄한 ChArUco 보드, 또는 잘 보이는 로봇)이 있어야 미터 단위가 정확합니다. 없으면 추정 크기를 쓰고 요약에 그렇게 적힙니다.
- **키 보안**: API 키와 토큰은 GUI 프로세스 안에만 있고, **기억**을 켰을 때만 `~/.config/real2sim_gui/anthropic_key`(권한 600)에 저장됩니다. GUI는 `127.0.0.1`에서만 열립니다.
- **확인된 범위**: 실제 GPU 서버에서 영상으로 장면이 만들어지는 것까지 확인했습니다. 원격 보기(WebRTC/VNC)는 아직 실제 서버에서 확인 전입니다.
- **업데이트**: `git pull && git submodule update --init --depth 1 real2worlds2real && bash scripts/setup.sh` (설치 때 붙인 옵션도 같이). `runs/`와 설정은 그대로 남습니다.

## 문서

| 문서 | 내용 |
|---|---|
| 📘 [사용자 매뉴얼](docs/MANUAL.md) | 설치, 원격 서버, 촬영 요령, 화면 구성, 작업 만들기, 결과 보기, 로봇, API 키와 비용, 문제 해결, FAQ |
| 🤖 [AGENTS.md](AGENTS.md) | AI 코딩 도구가 읽고 그대로 설치·실행하는 지침 |
| 🦾 [robots/README.md](robots/README.md) | RB-Y1 / DG-5F-M 모델, 손 장착 방향 조정, 다른 로봇 추가 |
| 🧩 [DESIGN.md](DESIGN.md) | 설계와 구현 결정 (개발자용) |

## 크레딧

장면 재구성은 UC Berkeley · UIUC · CMU · NVIDIA 팀의 [Real2Worlds2Real](https://github.com/real2worlds2real/real2worlds2real)
([arXiv:2611.31098](https://arxiv.org/abs/2611.31098), MIT 라이선스)을 git 서브모듈로 가져다 씁니다. 이 환경에 맞춘 작은 수정은 원본을 바꾸지 않고 `patches/`에 두고 설치할 때 적용합니다.
RB-Y1 모델은 [Rainbow Robotics rby1-sdk](https://github.com/RainbowRobotics/rby1-sdk)(Apache-2.0), DG-5F-M 모델은 [Tesollo dg5f_ros2](https://github.com/tesollodelto/dg5f_ros2)(BSD-3-Clause)에서 왔습니다.
