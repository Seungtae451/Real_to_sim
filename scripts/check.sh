#!/usr/bin/env bash
# 작업 실행 전 점검: 이 PC에 필요한 것이 다 있는지 확인하고, 부족한 것과 해결 명령을 보여 줍니다.
# GUI 오른쪽의 '환경 점검'과 같은 항목에 정밀 모드 가중치(MoGe-2, SAM 3, SAM 3D)와 패키지 import 검사가 더해집니다.
#   bash scripts/check.sh                 정밀 모드 기준 (기본)
#   bash scripts/check.sh --route quick   빠른 모드 기준
#   bash scripts/check.sh --fast          정밀 모드 패키지 import 검사 생략
# 부족한 것이 있으면 종료 코드 1.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -x .venv/bin/python ] || { echo "먼저 설치: bash scripts/setup.sh"; exit 1; }
exec .venv/bin/python real2sim_gui/checks.py "$@"
