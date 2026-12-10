# Real to Sim GUI

로봇을 넣고 싶은 실제 환경을 **영상으로 찍어 넣고 Claude API 키를 입력하면, Isaac Sim에서 실행할 수 있는 시뮬레이션 환경(USD)을 만들어 주는** GUI입니다.

재구성은 직접 만들지 않고, UC Berkeley · UIUC · CMU · NVIDIA 팀이 공개한 **[Real2Worlds2Real](https://github.com/real2worlds2real/real2worlds2real)**
([논문 arXiv:2611.31098](https://arxiv.org/abs/2611.31098), MIT 라이선스)을 그대로 씁니다. 원래 GPT-6 Astra 에이전트가 실행하도록 만든 real-to-sim-to-real
파이프라인이고, 저장소 문서에 따르면 Claude 같은 코딩 에이전트가 직접 실행해도 됩니다. 이 GUI는 입력한 Claude API 키로 **Claude Code 에이전트**를 실행해 그 파이프라인을 돌리고,
진행 상황과 결과를 화면에 보여 줍니다.

디자인은 [subtask_labeling_gui](https://github.com/Seungtae451/subtask_labeling_gui) · [Image_Augmentation_GUI](https://github.com/Seungtae451/Image_Augmentation_GUI)와
같은 스타일(로컬 브라우저 앱, 다크 테마, 3단 레이아웃)이고, 설치 방식은 [Supermimic_GUI](https://github.com/Seungtae451/Supermimic_GUI)(원본 코드는 git 서브모듈, `scripts/setup.sh`)를 따랐습니다.

**처음 쓰는 분은 [사용자 매뉴얼](docs/MANUAL.md)을 보세요** (설치, 촬영 요령, 화면 설명, 비용, 문제 해결).

![screen](docs/screen.png)

## 동작 방식

```
영상/사진 ──> GUI (127.0.0.1:7880) ──> Claude Code 에이전트 (claude -p, 입력한 API 키)
                                          │  Real2Worlds2Real의 AGENTS.md / skills를 따라 작업
                                          ├─ 영상 프레임 확인, 물체·책상·방 파악
                                          ├─ Blender 4.5로 물체를 편집 가능한 모델로 작성
                                          ├─ Isaac Sim 5.1 (PhysX)에서 물리 검사, 장면 조립·검수
                                          └─ runs/<작업>/output/scene.usdz  + 미리보기 + 한국어 요약
```

- **빠른 모드**: Blender 모델링 + Isaac Sim 물리 검사로 상호작용 가능한 장면을 만듭니다. 필요: Blender 4.5, bubblewrap, Isaac Sim 5.1(docker 이미지), NVIDIA GPU.
- **정밀 모드**: 한 바퀴 돌며 찍은 영상에서 카메라를 보정해 **미터 단위 장면 + 로봇 배치**까지 합니다. 위에 더해 GPU 재구성 환경(`setup.sh --full`, SAM 3D 등)이 필요합니다.
- **자동**: 정밀 환경이 있고 로봇을 골랐으면 정밀, 아니면 빠른 모드.
- 에이전트는 사람에게 질문하지 않고 스스로 판단해 `output/decisions.md`에 기록합니다. 필요한 프로그램이 없으면 `output/BLOCKED.md`에 해결 명령을 적고 멈춥니다.
- 결과 화면에서 추가 지시(예: "서랍을 열리게 해 줘")를 보내면 같은 에이전트 세션이 이어서 고칩니다.

## 설치 (Linux, NVIDIA RTX GPU)

```bash
sudo apt-get install -y git bubblewrap
git clone --recursive https://github.com/Seungtae451/Real_to_sim.git
cd Real_to_sim
bash scripts/setup.sh            # GUI + Real2Worlds2Real 호스트 환경 + Claude Code + Blender 4.5
bash scripts/setup.sh --isaac    # Isaac Sim 5.1 / Isaac Lab 2.3 docker 이미지 받기 (약 20 GB, Docker + NVIDIA Container Toolkit 필요)
bash scripts/setup.sh --full     # (선택) 정밀 모드용 GPU 재구성 환경 (conda, 약 30분, SAM 3D 가중치는 Hugging Face 승인 필요)
```

`setup.sh`가 하는 일: 서브모듈(real2worlds2real) 받기 → uv 준비 (없으면 `wheels/tools/`에서 풀기) → Python 3.12 `.venv` →
Real2Worlds2Real 패키지(`real2sim`, `policy_development`, `end_to_end`) 설치 → Claude Code 설치(없을 때, 공식 설치 스크립트) →
Blender 4.5 LTS(공식 빌드, SHA256 확인) → 점검 → 자체 테스트(가짜 에이전트로 GUI 전체 동작 확인).

GUI 자체는 Python 표준 라이브러리만 씁니다. Real2Worlds2Real 패키지는 PyPI(또는 `PYPI_MIRROR`)에서 받고, 사내 인증서는 `SSL_CERT_FILE=...`로 줍니다.
이미 Isaac Lab 2.3을 설치해 둔 PC는 docker 대신 GUI 설정에서 **Isaac 실행 방식 = local**, **Isaac Lab 경로**를 넣으면 됩니다.

## 실행

```bash
bash scripts/run_gui.sh          # 브라우저에서 http://127.0.0.1:7880/ 이 열립니다
```

원격 서버라면 내 PC에서 `ssh -N -L 7880:127.0.0.1:7880 <사용자>@<서버>` 후 `http://localhost:7880/`을 엽니다. 영상은 브라우저에서 끌어 놓으면 서버로 올라갑니다.

## 사용법

1. 위쪽에 **Claude API 키**(`sk-ant-...`, [console.anthropic.com](https://console.anthropic.com/)에서 발급)를 넣고 **적용**, **확인**으로 키를 점검합니다. **기억**을 켜면 이 PC의 `~/.config/real2sim_gui/anthropic_key`(권한 600)에 저장됩니다.
2. 오른쪽 **환경 점검**이 모두 초록(정밀 모드·결과 보기 항목은 노랑이어도 됨)인지 확인합니다. 빨간 항목 밑에 해결 명령이 나옵니다.
3. 가운데에 영상(또는 사진 여러 장)을 끌어 놓고, 로봇이 할 일을 한국어로 적고, 로봇·결과 범위·재구성 방식을 고른 뒤 **시뮬레이션 만들기 시작**.
4. 에이전트의 말과 실행한 명령이 실시간으로 나옵니다 (명령 줄을 누르면 결과가 펼쳐짐). 장면 하나에 보통 수십 분~수 시간 걸립니다.
5. 끝나면 오른쪽 **결과**에 `scene.usdz`, 미리보기 이미지, 한국어 요약이 나옵니다. **Isaac Sim에서 열기**(설정에 Isaac Sim `python.sh` 경로 필요) 또는
   Isaac Sim 5.1에서 File > Open으로 열고 Play를 누르면 물리가 돌아갑니다.

## 로봇 (RB-Y1, DG-5F-M 손)

`robots/`에 **Rainbow RB-Y1**(기본 그리퍼)과 **RB-Y1 + Tesollo DG-5F-M 양손 교체** URDF가 들어 있고, GUI 로봇 목록 맨 위에 나옵니다.
영상에 로봇이 찍혀 있으면 에이전트가 이 모델로 로봇 위치와 크기를 맞춥니다. 다른 로봇도 `robots/<이름>/`에 URDF와 `robot.json`을 넣으면 목록에 추가됩니다.
손 장착 방향·어댑터 두께 조정과 추가 방법은 [robots/README.md](robots/README.md)를 보세요.

## 비용

에이전트는 Anthropic API를 쓰므로 입력한 키의 계정에 비용이 청구됩니다. 화면 아래에 턴 수, 토큰, 누적 비용이 표시되고,
설정의 **비용 상한 (USD)**(기본 30달러, 실행 한 번 기준)을 넘으면 에이전트가 멈춥니다. 모델은 위쪽에서 고릅니다 (기본 Claude Opus 5.5, 저렴하게는 Sonnet 5.5).

## 폴더 구조

```
Real_to_sim/
├── real2sim_gui/
│   ├── real2sim_gui.py      # 서버 (127.0.0.1:7880)
│   ├── page.html            # 화면
│   ├── agent.py             # 작업 관리, Claude Code 실행 (claude --bare -p, stream-json 파싱), API 키 처리
│   ├── prompt_template.md   # 에이전트에게 주는 지시 (입력, 환경, 산출물 규칙)
│   ├── checks.py            # 환경 점검 (claude, Blender, bubblewrap, GPU, Isaac Sim, 정밀 환경)
│   ├── selftest.py          # 가짜 claude로 전체 흐름 확인 (setup.sh가 실행)
│   └── tools/open_in_isaac.py  # 결과 USD를 Isaac Sim 창으로 열기
├── real2worlds2real/        # [submodule] real2worlds2real/real2worlds2real (원본 그대로)
├── runs/<작업>/              # input/, output/ (scene.usdz, previews/, summary.md), harness/, work/, 로그 (git 제외)
├── wheels/tools/            # uv 휠 (막힌 네트워크용)
├── scripts/setup.sh, run_gui.sh
├── docs/MANUAL.md
└── DESIGN.md
```

## 한계

- 이 저장소를 만든 클라우드 환경에는 GPU·Blender·Isaac Sim이 없어, **실제 영상으로 끝까지 돌린 결과는 아직 없습니다.** GUI, 작업 관리, 에이전트 실행·중지·이어서 실행은
  가짜 에이전트와 실제 Claude Code CLI(인증 오류까지)로 확인했습니다. 첫 실행 결과를 알려 주시면 프롬프트와 설정을 맞추겠습니다.
- 장면 품질과 걸리는 시간은 Real2Worlds2Real 파이프라인과 모델에 달려 있습니다. 보이지 않는 부분(뒷면, 내부 등)은 추정이며 요약에 적힙니다.
- 실제 크기(미터)는 영상 속 기준(체커보드, 로봇 관절 등)이 있어야 근거가 생깁니다. 없으면 추정 크기로 표시됩니다.
