# Real to Sim GUI

**방을 한 바퀴 찍은 영상을 넣으면, Isaac Sim에서 바로 열리는 시뮬레이션 장면(`scene.usdz`)을 만들어 주는 브라우저 GUI입니다.**

> "이 책상 앞에 RB-Y1을 세워 두고 시뮬레이션해 보고 싶어."
>
> → 책상 주변을 휴대폰으로 한 바퀴 찍어 끌어 놓고, 원하는 것을 한국어로 적고, **시뮬레이션 만들기 시작**을 누르면
> Claude 에이전트가 물체·작업대·방을 모델링하고 물리 검사까지 마친 장면을 돌려줍니다.

![Linux x86_64](https://img.shields.io/badge/Linux-x86__64-333) ![NVIDIA RTX](https://img.shields.io/badge/GPU-NVIDIA_RTX-76b900) ![Isaac Sim 5.1 | 6.2](https://img.shields.io/badge/Isaac_Sim-5.1_%7C_6.2-76b900) ![Claude Code](https://img.shields.io/badge/agent-Claude_Code-d97757) ![local only](https://img.shields.io/badge/GUI-127.0.0.1:7880-2ea44f)

![screen](docs/screen.png)

> [!TIP]
> **설치를 AI에게 맡길 수 있습니다.** Claude Code 같은 AI 코딩 에이전트에 아래 한 줄을 붙여 넣으면,
> [AGENTS.md](AGENTS.md)를 읽고 내 PC / 원격 서버 / 회사망을 스스로 판단해 설치, 실행, 환경 점검까지 합니다.
>
> ```
> https://github.com/Seungtae451/Real_to_sim/blob/main/AGENTS.md 읽고 그대로 따라서 설치하고 실행해 줘
> ```

---

## 무엇을 해 주나요

| | |
|---|---|
| 🎥 **영상 → 시뮬레이션 장면** | 영상(또는 사진 여러 장)을 끌어 놓으면 물체, 작업대, 방을 편집 가능한 모델로 만들고 Isaac Sim(PhysX)에서 물리 검사를 거친 `scene.usdz`를 줍니다. |
| 🤖 **에이전트가 끝까지 진행** | Claude Code 에이전트가 공개 파이프라인 [Real2Worlds2Real](https://github.com/real2worlds2real/real2worlds2real)을 처음부터 끝까지 돌립니다. 중간에 질문하지 않고, 막히면 다른 방법으로 우회해 한계를 적은 장면이라도 끝까지 만듭니다. 판단 근거는 `decisions.md`에 남습니다. |
| 👀 **진행 상황이 실시간으로** | 에이전트의 설명과 실행한 명령이 화면에 흐릅니다. 턴 수, 토큰, 누적 비용도 함께 보입니다. |
| 💬 **말로 고치기** | 결과를 보고 "서랍을 열리게 해 줘", "컵을 하나 더 놓아 줘"처럼 추가 지시를 보내면 같은 에이전트가 이어서 고칩니다. |
| 🦾 **우리 로봇 그대로** | **Rainbow RB-Y1**과 **RB-Y1 + Tesollo DG-5F-M 양손** 모델이 들어 있습니다. 영상에 로봇이 찍혀 있으면 그 로봇 모델로 위치와 크기를 맞춥니다. URDF를 넣으면 다른 로봇도 추가됩니다. |
| 📏 **빠른 모드 / 정밀 모드** | **빠른 모드**는 바로 쓸 수 있는 장면을, **정밀 모드**는 카메라를 보정해 **미터 단위 장면 + 로봇 배치**까지 만듭니다. |
| 🖥️ **원격 서버에서도** | GPU 서버에 SSH(MobaXterm 등)로 접속해 써도 됩니다. GUI는 SSH 터널로, Isaac Sim 화면은 WebRTC 스트리밍이나 VNC로 내 PC에서 봅니다. |
| 🩺 **환경 점검 내장** | 필요한 것이 준비됐는지 화면에서 초록/빨강으로 보여 주고, 빨간 항목에는 해결 명령을 같이 적어 줍니다. |
| 💰 **비용 상한** | 실행 한 번당 비용 상한(기본 30달러)을 넘으면 에이전트가 멈춥니다. API 키 대신 Claude 구독(Pro/Max) 로그인으로도 돌릴 수 있습니다. |

## 어떻게 흘러가나요

```
영상/사진 + 원하는 것 ──▶ GUI (127.0.0.1:7880) ──▶ Claude Code 에이전트 (API 키 또는 구독 로그인)
                                                  │  Real2Worlds2Real 지침을 따라 작업
                                                  ├─ 영상 프레임 확인, 물체·작업대·방 파악
                                                  ├─ Blender 4.5로 물체를 편집 가능한 모델로 작성
                                                  ├─ Isaac Sim 5.1 또는 6.2 (PhysX)에서 물리 검사, 장면 조립·검수
                                                  └─ runs/<작업>/output/scene.usdz + 미리보기 + 한국어 요약
```

---

## 시작하기

### 1. 준비물

- **Linux x86_64** PC나 서버 (Ubuntu 22.04 / 24.04 권장). Windows·macOS에서는 돌아가지 않습니다.
- **NVIDIA RTX GPU**와 드라이버. GPU가 없어도 GUI는 켜지지만 장면은 만들 수 없습니다.
- `git`, `bubblewrap`: `sudo apt-get install -y git bubblewrap`
- 디스크 약 30 GB 이상 (정밀 모드까지 쓰면 그 이상)
- Claude **API 키** 또는 **Claude 구독(Pro/Max) 계정** 중 하나

### 2. 설치

```bash
git clone --recursive https://github.com/Seungtae451/Real_to_sim.git
cd Real_to_sim
bash scripts/setup.sh            # 기본 설치. 끝에 "selftest passed"와 환경 점검 결과가 나옵니다
```

그다음 **Isaac Sim을 하나 고릅니다.** 대부분은 1번, 새 NVIDIA 드라이버에서 Isaac Sim 5.1이 켜지자마자 죽는 PC는 2번입니다.

| | 명령 | 설명 |
|---|---|---|
| 1 | `bash scripts/setup.sh --isaac` | Isaac Sim 5.1 docker 이미지 (약 20 GB, Docker + NVIDIA Container Toolkit 필요) |
| 2 | `bash scripts/setup.sh --isaac62` | Isaac Sim 6.2를 이 폴더(`envs/isaac62`)에만 설치. 다른 Isaac Sim·Python·드라이버는 건드리지 않습니다 ([매뉴얼 2.6](docs/MANUAL.md#26-isaac-sim-62-51이-안-뜨는-pc)) |
| 3 | (설치 없음) | Isaac Lab 2.3이 이미 있으면 GUI **설정**에서 **Isaac 실행 방식 = local**과 **Isaac Lab 경로**만 넣습니다 |

**정밀 모드**(미터 단위 장면 + 로봇 배치)까지 쓰려면 한 번 더:

```bash
bash scripts/setup.sh --full     # 약 10~30분. conda 없이 설치되고, 장면 재질 텍스처도 같이 받습니다
```

SAM 3D 가중치는 Hugging Face에서 접근 승인을 받은 뒤 `hf auth login`을 해 두어야 받아집니다 ([매뉴얼 2.5](docs/MANUAL.md#25-정밀-모드-선택)).

> [!NOTE]
> **회사망**이라면 사내 PyPI 미러와 인증서를 앞에 붙입니다.
> `PYPI_MIRROR=https://<사내 미러>/.../simple SSL_CERT_FILE=/path/ca.pem bash scripts/setup.sh`
> 장면 재질 텍스처(Poly Haven)는 Python 대신 `curl`로 받기 때문에, 회사 프록시 인증서 때문에 Python 다운로드가 막히는 곳에서도 받아집니다.
> 자세한 내용은 [매뉴얼 2.3](docs/MANUAL.md#23-회사망에서-설치하기).

빠진 것이 없는지는 언제든 다시 확인할 수 있습니다. 빠진 항목과 해결 명령이 번호 목록으로 나옵니다.

```bash
bash scripts/check.sh
```

### 3. 실행

```bash
bash scripts/run_gui.sh          # 브라우저에서 http://127.0.0.1:7880/ 이 열립니다
```

**원격 GPU 서버**(MobaXterm 등 SSH로 접속)에서 쓴다면:

```bash
# 서버에서: GUI를 tmux 안에서 켜 둡니다 (SSH가 끊겨도 작업이 계속 돕니다)
tmux new -s real2sim
bash scripts/run_gui.sh --no-browser

# 내 PC에서: 터널을 열고 브라우저로 http://localhost:7880/
ssh -N -L 7880:127.0.0.1:7880 <사용자>@<서버 주소>
```

MobaXterm에서는 **Tunneling** 메뉴로 같은 터널(로컬 포트 7880 → 서버의 `127.0.0.1:7880`)을 만들어도 됩니다.

### 4. 첫 장면 만들기

1. 위쪽 입력칸에 **API 키**(`sk-ant-api...`)나 **구독 토큰**(`claude setup-token`으로 만든 `sk-ant-oat...`)을 넣고 **적용** → **확인**.
   서버에서 `claude auth login`으로 구독 계정에 로그인해 두었다면 입력칸은 비워 둡니다 ([매뉴얼 10장](docs/MANUAL.md#10-api-키와-비용)).
2. 오른쪽 **환경 점검**에 빨간 항목이 없는지 봅니다. 노란 항목(정밀 모드, 결과 보기)은 그 기능을 쓸 때만 필요합니다.
3. 영상을 끌어 놓고, **로봇이 할 일 / 원하는 결과**를 적고, 로봇과 재구성 방식을 고른 뒤 **시뮬레이션 만들기 시작**.
   잡을 물체 없이 **환경만** 필요하면 그렇다고 적어 주세요 (예: "작업대 위에 잡을 물체 없음. 로봇과 작업대가 있는 환경만").
4. 수십 분~수 시간 뒤 오른쪽 **결과**에 `scene.usdz`, 미리보기, 한국어 요약이 나옵니다.

촬영 요령은 [매뉴얼 4장](docs/MANUAL.md#4-촬영-요령)에 있습니다. 결과가 좋으려면 촬영이 가장 중요합니다.

### 5. 결과를 Isaac Sim으로 보기

- **내 PC에서 돌렸다면**: 결과 칸의 **Isaac Sim에서 열기**를 누르거나, Isaac Sim에서 File > Open → `runs/<작업>/output/scene.usdz`.
- **SSH로 접속한 서버라면**: MobaXterm의 X11 화면으로는 Isaac Sim이 나오지 않습니다. 서버에서

  ```bash
  bash scripts/view_scene.sh runs/<작업>/output/scene.usdz
  ```

  를 실행하고, 내 PC의 **Isaac Sim WebRTC Streaming Client**에서 스크립트가 알려 준 서버 주소로 Connect합니다.
  검은 화면이거나 연결이 안 되면(UDP가 막힌 망) `--vnc`를 붙여 MobaXterm의 VNC로 봅니다. 자세한 순서는 [매뉴얼 8.1](docs/MANUAL.md#81-sshmobaxterm로-접속한-서버에서-보기).

### 업데이트

```bash
git pull && git submodule update --init --depth 1 real2worlds2real && bash scripts/setup.sh
```

GUI가 켜져 있었다면 끄고(Ctrl+C) 다시 켭니다. 작업 기록(`runs/`)과 설정(`settings.json`)은 그대로 남습니다.
정밀 모드나 Isaac Sim 6.2를 쓰고 있다면 설치할 때 붙였던 `--full`, `--isaac62`도 같이 붙여 주세요 (이미 설치된 부분은 건너뜁니다).

---

## 상세 문서

| 문서 | 내용 |
|---|---|
| [사용자 매뉴얼](docs/MANUAL.md) | 설치, 원격 서버, **촬영 요령**, 화면 설명, 결과 보기, API 키와 비용, **문제 해결**, 자주 묻는 질문 |
| [AGENTS.md](AGENTS.md) | AI 에이전트가 읽는 설치·실행 지침 |
| [robots/README.md](robots/README.md) | RB-Y1 / DG-5F-M 모델, 손 장착 방향 조정, 다른 로봇 추가 |
| [DESIGN.md](DESIGN.md) | 개발자용 설계 기록 (영문) |

## 알아 두세요

- **비용**: API 키로 돌리면 그 계정에 요금이 청구되고, 구독 로그인으로 돌리면 구독 사용량에서 차감됩니다. 장면 하나에 보통 수십 분~수 시간 걸립니다. 설정의 **비용 상한 (USD)**(기본 30달러/실행)에 걸리면 멈추고, 상한을 올린 뒤 **이어서 실행**하면 됩니다.
- **실제 크기**: 영상 속에 크기 기준(인쇄한 ChArUco 보드, 또는 잘 보이는 로봇)이 있어야 미터 단위가 정확합니다. 없으면 추정 크기를 쓰고, 요약에 "크기 검증 안 됨"이라고 적힙니다.
- **보이지 않는 부분**(뒷면, 내부 등)은 추정이며 요약에 적힙니다.
- **결과 상태**: **성공** / **일부**(장면은 있지만 검사 하나 이상을 통과하지 못함, 요약에 이유가 적힘) / **막힘**(장면을 만들 수 없음, `BLOCKED.md`에 해결 명령).
- **키 보안**: API 키와 토큰은 GUI 프로세스 안에만 있고, **기억**을 켰을 때만 `~/.config/real2sim_gui/anthropic_key`(권한 600)에 저장됩니다. 로그에는 가려서 남습니다. GUI는 `127.0.0.1`에서만 열립니다.
- **확인된 범위**: 실제 GPU 서버에서 영상으로 장면(`scene.usdz`)이 만들어지는 것까지 확인했습니다. 원격 보기(WebRTC/VNC)는 아직 실제 서버에서 확인 전입니다. 문제가 생기면 `runs/<작업>/stream.jsonl`과 `output/decisions.md`를 함께 알려 주세요.

## 크레딧

장면 재구성은 UC Berkeley · UIUC · CMU · NVIDIA 팀의 [Real2Worlds2Real](https://github.com/real2worlds2real/real2worlds2real)
([arXiv:2611.31098](https://arxiv.org/abs/2611.31098), MIT 라이선스)을 git 서브모듈로 가져다 씁니다. 이 PC 환경에 맞춘 작은 수정은 원본을 바꾸지 않고 `patches/`에 따로 두고 설치할 때 적용합니다.
RB-Y1 모델은 [Rainbow Robotics rby1-sdk](https://github.com/RainbowRobotics/rby1-sdk)(Apache-2.0), DG-5F-M 모델은 [Tesollo dg5f_ros2](https://github.com/tesollodelto/dg5f_ros2)(BSD-3-Clause)에서 왔습니다.
