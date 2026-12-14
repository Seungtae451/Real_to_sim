#!/usr/bin/env bash
# 장면 재질(바닥·벽·작업대 표면) 텍스처를 준비합니다. 정밀 모드의 materials 단계가 이 텍스처 중에서 고릅니다.
#   bash scripts/setup_assets.sh            절차 생성 텍스처(오프라인) + Poly Haven CC0 텍스처·모델(curl로 받기)
#   bash scripts/setup_assets.sh --offline  절차 생성 텍스처만 (인터넷 없이)
# 회사망에서 Python이 프록시 인증서를 거부해도 curl은 시스템 인증서를 쓰므로 받아집니다. 못 받은 것은 건너뜁니다.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=real2worlds2real/real2sim/envs/recon/bin/python
[ -x "$PY" ] || { echo "정밀 모드 환경이 없습니다: bash scripts/setup.sh --full"; exit 1; }
exec "$PY" real2sim_gui/tools/fetch_assets.py "$@"
