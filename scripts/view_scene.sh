#!/usr/bin/env bash
# See a generated scene in Isaac Sim when you are logged in to this server over SSH (MobaXterm, PuTTY, ssh).
#   bash scripts/view_scene.sh runs/<작업>/output/scene.usdz          # WebRTC stream (default)
#   bash scripts/view_scene.sh --vnc runs/<작업>/output/scene.usdz    # VNC fallback when UDP is blocked
#   bash scripts/view_scene.sh                                       # empty stage
# Options: --play, --ip <server address the client uses>, --vnc-port 5901, plus any open_in_isaac.py option.
# Isaac Sim: settings.json "isaac_python", else envs/isaac62, else the first one the GUI finds (ISAAC_PY= overrides).
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
MODE=stream; IP=""; VNC_PORT=5901; PASS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --vnc) MODE=vnc ;;
    --stream) MODE=stream ;;
    --ip) IP="$2"; shift ;;
    --vnc-port) VNC_PORT="$2"; shift ;;
    --camera) PASS+=("$1" "$2"); shift ;;
    -h|--help) sed -n '2,7p' "$0"; exit 0 ;;
    --*) PASS+=("$1") ;;
    *) [ -e "$1" ] || { echo "파일이 없습니다: $1" >&2; exit 1; }; PASS+=(--usd "$(readlink -f "$1")") ;;
  esac
  shift
done

PY="${ISAAC_PY:-}"
if [ -z "$PY" ] && [ -x .venv/bin/python ]; then
  PY="$(.venv/bin/python -c "import sys; sys.path.insert(0, 'real2sim_gui'); import agent; print(agent.isaac_python(agent.load_settings()))" 2>/dev/null || true)"
fi
[ -n "$PY" ] || PY="$ROOT/envs/isaac62/bin/python"
[ -x "$PY" ] || { echo "Isaac Sim을 찾지 못했습니다: bash scripts/setup.sh --isaac62  (또는 ISAAC_PY=/path/to/python.sh)" >&2; exit 1; }

unset PYTHONPATH PYTHONHOME VIRTUAL_ENV
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
SCRIPT="$ROOT/real2sim_gui/tools/open_in_isaac.py"
SSH_IP="$(echo "${SSH_CONNECTION:-}" | awk '{print $3}')"
CLIENT_IP="$(echo "${SSH_CONNECTION:-}" | awk '{print $1}')"

if [ "$MODE" = stream ]; then
  IP="${IP:-${SSH_IP:-$(hostname -I 2>/dev/null | awk '{print $1}')}}"
  if command -v ss >/dev/null && ss -ltn 2>/dev/null | grep -q ':49100 '; then
    echo "포트 49100이 이미 쓰이고 있습니다. 다른 Isaac Sim 스트림이 켜져 있으면 먼저 끄세요 (File > Exit 또는 Ctrl+C)." >&2
    exit 1
  fi
  cat <<MSG
================================================================================
 Isaac Sim을 서버 화면 없이 켜고, 화면을 WebRTC로 내 PC에 보냅니다.
 1. 내 PC(${CLIENT_IP:-MobaXterm을 쓰는 PC})에 "Isaac Sim WebRTC Streaming Client"를 설치합니다 (한 번만).
    https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/download.html  (Latest Release)
 2. 아래에 "STREAM READY" 줄이 나오면 (처음엔 셰이더 컴파일로 몇 분) 클라이언트의 Server 칸에
        ${IP}
    를 넣고 Connect. 포트 칸은 기본값(49100) 그대로 둡니다.
 3. 내 PC -> 서버로 TCP 49100, UDP 47998이 열려 있어야 합니다. 검은 화면/연결 실패면:
        bash scripts/view_scene.sh --vnc <장면 파일>
 끄기: 스트림 화면에서 File > Exit, 또는 여기서 Ctrl+C
================================================================================
MSG
  exec "$PY" "$SCRIPT" --stream --public-ip "$IP" "${PASS[@]}"
fi

# --- VNC fallback: Isaac Sim's normal window on a virtual X display, shown through VNC over the SSH connection ---
LOGP="/tmp/r2s_vnc_$(id -un)"
DISP=":${R2S_VNC_DISPLAY:-77}"
PIDS=()
cleanup() { for p in "${PIDS[@]}"; do kill "$p" 2>/dev/null || true; done; }
trap cleanup EXIT INT TERM
if command -v Xvnc >/dev/null; then          # TigerVNC / TurboVNC: X server and VNC server in one
  Xvnc "$DISP" -geometry 1920x1080 -depth 24 -rfbport "$VNC_PORT" -localhost -SecurityTypes None \
       -AlwaysShared >$LOGP.xvnc.log 2>&1 &
  PIDS+=($!)
elif command -v Xvfb >/dev/null && command -v x11vnc >/dev/null; then
  Xvfb "$DISP" -screen 0 1920x1080x24 +extension GLX >$LOGP.xvfb.log 2>&1 &
  PIDS+=($!)
  sleep 2
  x11vnc -display "$DISP" -rfbport "$VNC_PORT" -localhost -nopw -forever -shared -quiet \
         >$LOGP.x11vnc.log 2>&1 &
  PIDS+=($!)
else
  echo "VNC 서버가 없습니다. 관리자에게 아래 중 하나 설치를 요청하세요:" >&2
  echo "  sudo apt install tigervnc-standalone-server      # 또는: sudo apt install xvfb x11vnc" >&2
  exit 1
fi
sleep 2
for p in "${PIDS[@]}"; do kill -0 "$p" 2>/dev/null || { echo "VNC 서버가 바로 꺼졌습니다. 로그: $LOGP.*.log (다른 번호: R2S_VNC_DISPLAY=78)" >&2; exit 1; }; done
cat <<MSG
================================================================================
 가상 화면 ${DISP} 에 Isaac Sim 창을 띄웠고, 이 서버의 127.0.0.1:${VNC_PORT} 로 VNC를 엽니다 (서버 밖에서는 안 보임).
 MobaXterm에서 보기:
   Session > VNC > Remote hostname: localhost, Port: ${VNC_PORT}
   > Network settings > Connect through SSH gateway (jump host): 지금 SSH로 접속한 서버 주소 / 사용자
 (또는 Tunneling에서 로컬 ${VNC_PORT} -> localhost:${VNC_PORT} 를 만든 뒤 VNC로 localhost:${VNC_PORT})
 끄기: Isaac Sim 창을 닫거나 여기서 Ctrl+C (VNC 서버도 같이 꺼집니다)
================================================================================
MSG
DISPLAY="$DISP" "$PY" "$SCRIPT" "${PASS[@]}"
