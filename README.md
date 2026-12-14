# Real to Sim GUI

> [!TIP]
> **🤖 AI로 바로 설치하기: [AGENTS.md](AGENTS.md) 지원**
> Claude Code 같은 AI 코딩 에이전트에 아래 한 줄만 붙여 넣으세요. AI가 [AGENTS.md](AGENTS.md)를 읽고 환경(내 PC / 원격 서버 / 회사망)을 판단해 설치, 실행, 확인까지 스스로 합니다.
>
> ```
> https://github.com/Seungtae451/Real_to_sim/blob/main/AGENTS.md 읽고 그대로 따라서 설치하고 실행해 줘
> ```

**방을 한 바퀴 찍은 영상을 넣으면, Isaac Sim에서 바로 열리는 시뮬레이션 장면(USD)을 만들어 주는 브라우저 GUI입니다.**

> "이 책상 위에서 로봇이 컵을 서랍에 넣게 하고 싶어."
>
> → 책상 주변을 휴대폰으로 한 바퀴 찍어 끌어 놓고, 할 일을 한국어로 적고, **시작**을 누르면
> Claude 에이전트가 물체·책상·방을 모델링하고 물리 검사까지 마친 `scene.usdz`를 돌려줍니다.

![Linux x86_64](https://img.shields.io/badge/Linux-x86__64-333) ![NVIDIA RTX](https://img.shields.io/badge/GPU-NVIDIA_RTX-76b900) ![Isaac Sim 5.1 | 6.2](https://img.shields.io/badge/Isaac_Sim-5.1_%7C_6.2-76b900) ![Claude Code](https://img.shields.io/badge/agent-Claude_Code-d97757) ![local only](https://img.shields.io/badge/GUI-127.0.0.1:7880-2ea44f)

![screen](docs/screen.png)

---

## 이런 분께 필요합니다

- 로봇 학습·검증용 **시뮬레이션 환경을 실제 작업 공간과 똑같이** 만들고 싶은 분
- Blender나 USD를 직접 만지지 않고 **영상만으로** 장면을 얻고 싶은 분
- 공개된 real-to-sim 파이프라인을 써 보고 싶지만 **명령줄 설정에 시간을 쓰기 싫은** 분
- RB-Y1(+ DG-5F-M 손) 같은 **우리 로봇을 장면 안에 정확히 배치**해야 하는 분

## 무엇을 해 주나요

| | |
|---|---|
| 🎥 **영상 → 시뮬레이션 장면** | 영상이나 사진 여러 장을 끌어 놓으면 물체, 책상, 방을 편집 가능한 모델로 만들고 Isaac Sim 5.1(PhysX)에서 물리 검사를 거친 `scene.usdz`를 줍니다. |
| 🤖 **에이전트가 알아서 진행** | 입력한 Claude API 키(또는 Claude 구독 로그인)로 Claude Code 에이전트가 공개 파이프라인 [Real2Worlds2Real](https://github.com/real2worlds2real/real2worlds2real)을 처음부터 끝까지 돌립니다. 중간에 질문하지 않고, 판단 근거는 `decisions.md`에 남깁니다. |
| 👀 **진행 상황이 실시간으로** | 에이전트의 설명과 실행한 명령이 화면에 흐르고, 명령을 누르면 결과가 펼쳐집니다. 턴 수, 토큰, 누적 비용도 함께 보입니다. |
| 💬 **말로 고치기** | 결과를 보고 "서랍을 열리게 해 줘", "컵을 하나 더 놓아 줘"처럼 추가 지시를 보내면 같은 에이전트가 이어서 고칩니다. |
| 🦾 **우리 로봇 그대로** | **Rainbow RB-Y1**과 **RB-Y1 + Tesollo DG-5F-M 양손** 모델이 들어 있습니다. 영상에 로봇이 찍혀 있으면 로봇 모델로 위치와 크기를 맞춥니다. URDF만 넣으면 다른 로봇도 추가됩니다. |
| 📏 **빠른 모드 / 정밀 모드** | 빠른 모드는 바로 쓸 수 있는 상호작용 장면을, 정밀 모드는 카메라를 보정해 **미터 단위 장면 + 로봇 배치**까지 만듭니다. |
| 🩺 **환경 점검 내장** | Claude Code, Blender, bubblewrap, GPU, Isaac Sim이 준비됐는지 화면에서 초록/빨강으로 보여 주고, 빨간 항목에는 해결 명령을 같이 적어 줍니다. |
| 💰 **비용 상한** | 실행 한 번당 비용 상한(기본 30달러)을 넘으면 에이전트가 멈춥니다. 모델도 화면에서 고릅니다 (기본은 계정에 맞는 Claude Code 기본 모델, 저렴하게는 Sonnet). |

## 어떻게 흘러가나요

```
영상/사진 + 할 일 ──▶ GUI (127.0.0.1:7880) ──▶ Claude Code 에이전트 (입력한 API 키)
                                                │  Real2Worlds2Real 지침을 따라 작업
                                                ├─ 영상 프레임 확인, 물체·책상·방 파악
                                                ├─ Blender 4.5로 물체를 편집 가능한 모델로 작성
                                                ├─ Isaac Sim 5.1 (PhysX)에서 물리 검사, 장면 조립·검수
                                                └─ runs/<작업>/output/scene.usdz + 미리보기 + 한국어 요약
```

## 사용 시나리오

**1. 실험실 책상을 시뮬레이션으로**
책상 주변을 30초~2분 동안 천천히 한 바퀴 찍습니다 → 영상을 끌어 놓고 "로봇이 머그컵을 집어 오른쪽 서랍에 넣는다"라고 적습니다 →
**시뮬레이션 만들기 시작**. 수십 분 뒤 오른쪽 **결과**에서 `scene.usdz`와 미리보기를 확인하고 **Isaac Sim에서 열기**를 누릅니다.

**2. 로봇이 찍힌 영상으로 정확한 배치까지**
RB-Y1이 화면에 보이게 찍고, 로봇 목록에서 **RB-Y1 + DG-5F-M**을, 재구성 방식에서 **정밀**을 고릅니다.
에이전트가 로봇 모델을 영상에 맞춰 위치·자세·크기를 찾고, 로봇은 물체로 만들지 않습니다.

**3. 결과를 대화로 다듬기**
결과 화면에서 추가 지시를 보냅니다: "서랍이 열리고 닫히게 관절을 넣어 줘", "바닥 마찰을 더 높여 줘". 같은 세션이 이어서 고치고 새 결과를 냅니다.

## 빠른 시작

**가장 쉬운 방법: AI에게 맡기기.** Claude Code에 아래 한 줄을 붙여 넣으면 [AGENTS.md](AGENTS.md)를 따라 설치부터 실행, 환경 점검까지 끝냅니다.

```
https://github.com/Seungtae451/Real_to_sim/blob/main/AGENTS.md 읽고 그대로 따라서 설치하고 실행해 줘
```

직접 설치하려면 (Linux x86_64, NVIDIA RTX GPU):

```bash
sudo apt-get install -y git bubblewrap
git clone --recursive https://github.com/Seungtae451/Real_to_sim.git
cd Real_to_sim
bash scripts/setup.sh            # GUI + 파이프라인 환경 + Claude Code + Blender 4.5 (끝에 "selftest passed")
bash scripts/setup.sh --isaac    # Isaac Sim 5.1 / Isaac Lab 2.3 docker 이미지 (약 20 GB, Docker + NVIDIA Container Toolkit 필요)
bash scripts/check.sh            # 작업 전 점검: 빠진 것과 해결 명령 (setup.sh 끝에도 자동 실행)
bash scripts/run_gui.sh          # 브라우저에서 http://127.0.0.1:7880/ 이 열립니다
```

- **원격 서버**라면 내 PC에서 `ssh -N -L 7880:127.0.0.1:7880 <사용자>@<서버>` 후 `http://localhost:7880/`을 엽니다. 영상은 브라우저에 끌어 놓으면 서버로 올라갑니다.
- 원격 서버에서 만든 장면을 **Isaac Sim 화면으로 보려면** `bash scripts/view_scene.sh runs/<작업>/output/scene.usdz` 후 내 PC의 Isaac Sim WebRTC Streaming Client로 서버 주소에 연결합니다 (MobaXterm X11로는 안 보임, [매뉴얼 8.1](docs/MANUAL.md#81-sshmobaxterm로-접속한-서버에서-보기)).
- **회사망**이라면 `PYPI_MIRROR=https://<미러>/.../simple`, `SSL_CERT_FILE=/path/ca.pem`을 앞에 붙여 `setup.sh`를 실행합니다.
- **Isaac Lab 2.3을 이미 설치한 PC**는 docker 대신 GUI 설정에서 **Isaac 실행 방식 = local**과 **Isaac Lab 경로**를 넣습니다.
- **Isaac Sim 5.1이 안 뜨는 PC**(새 드라이버에서 RTX 렌더러가 죽는 경우)는 `bash scripts/setup.sh --isaac62`로 Isaac Sim 6.2를 이 폴더(`envs/isaac62`)에만 설치해서 씁니다. 다른 Isaac Sim·Python과 섞이지 않습니다 ([매뉴얼 2.6절](docs/MANUAL.md#26-isaac-sim-62-51이-안-뜨는-pc)).
- **정밀 모드**가 필요하면 `bash scripts/setup.sh --full` (필요한 빌드 파일은 저장소에 포함, conda 불필요, 약 10~30분, SAM 3D 가중치는 Hugging Face 승인 필요).

화면이 뜨면:

1. 위쪽에 **Claude API 키**(`sk-ant-api...`)나 **구독 토큰**(`claude setup-token`으로 만든 `sk-ant-oat...`)을 넣고 **적용** → **확인**.
   API 키가 없으면 입력칸을 비우고 이 PC에서 `claude auth login`으로 Claude 구독(Pro/Max) 계정에 로그인해도 됩니다 ([매뉴얼 10장](docs/MANUAL.md#10-api-키와-비용)).
2. 오른쪽 **환경 점검**이 초록인지 확인합니다 (정밀 모드·결과 보기 항목은 노랑이어도 됩니다).
3. 영상을 끌어 놓고, 할 일을 적고, 로봇·결과 범위·재구성 방식을 고른 뒤 **시뮬레이션 만들기 시작**.

업데이트는 `git pull && git submodule update --init --depth 1 real2worlds2real && bash scripts/setup.sh`입니다. 작업 기록(`runs/`)과 설정은 그대로 남습니다.

## 상세 문서

| 문서 | 내용 |
|---|---|
| [사용자 매뉴얼](docs/MANUAL.md) | 설치, 원격 실행, **촬영 요령**, 화면 설명, 결과 열기, API 키와 비용, 문제 해결, 자주 묻는 질문 |
| [AGENTS.md](AGENTS.md) | AI 에이전트용 설치·실행 지침 |
| [robots/README.md](robots/README.md) | RB-Y1 / DG-5F-M 모델, 손 장착 방향 조정, 다른 로봇 추가 |
| [DESIGN.md](DESIGN.md) | 설계 기록 (구조, 에이전트 실행 방식, 확인한 것과 남은 위험) |

## 지원 환경

- **OS**: Linux x86_64 (Ubuntu 22.04 / 24.04 권장). Windows·macOS는 지원하지 않습니다.
- **GPU**: NVIDIA RTX 계열 + 드라이버 (Isaac Sim 5.1 요구 사항, 5.1이 안 뜨면 `--isaac62`로 6.2). GPU가 없어도 GUI는 켜지지만 장면은 만들 수 없습니다.
- **필요한 것**: `git`, `bubblewrap`, Docker + NVIDIA Container Toolkit (또는 로컬 Isaac Lab 2.3), 디스크 약 25 GB 이상
- **네트워크**: 설치할 때, 그리고 실행 중 에이전트가 Anthropic API를 쓸 때 필요합니다.

## 알아 두세요

- **비용**: 에이전트는 Anthropic API를 쓰므로 입력한 키의 계정에 비용이 청구됩니다. 장면 하나에 보통 수십 분~수 시간 걸립니다.
- **API 키 / 구독 토큰**: 이 PC의 GUI 프로세스 안에만 있고, **기억**을 켰을 때만 `~/.config/real2sim_gui/anthropic_key`(권한 600)에 저장됩니다. 로그에는 가려서 남습니다.
- **보안**: GUI는 `127.0.0.1`에서만 열리고, 다른 호스트 이름으로 온 요청은 거절합니다.
- **품질**: 보이지 않는 부분(뒷면, 내부 등)은 추정이며 요약에 적힙니다. 실제 크기(미터)는 영상 속 기준(체커보드, 로봇 등)이 있어야 근거가 생깁니다.
- **검증 상태**: GUI, 작업 관리, 에이전트 실행·중지·이어서 실행은 자체 테스트로 확인했지만, GPU 서버에서 실제 영상으로 끝까지 돌린 결과는 아직 없습니다. 첫 실행 결과를 알려 주시면 프롬프트와 설정을 맞추겠습니다.

## 크레딧

장면 재구성은 UC Berkeley · UIUC · CMU · NVIDIA 팀의 [Real2Worlds2Real](https://github.com/real2worlds2real/real2worlds2real)
([arXiv:2611.31098](https://arxiv.org/abs/2611.31098), MIT 라이선스)을 수정 없이 git 서브모듈로 가져다 씁니다.
RB-Y1 모델은 [Rainbow Robotics rby1-sdk](https://github.com/RainbowRobotics/rby1-sdk)(Apache-2.0), DG-5F-M 모델은 [Tesollo dg5f_ros2](https://github.com/tesollodelto/dg5f_ros2)(BSD-3-Clause)에서 왔습니다.
