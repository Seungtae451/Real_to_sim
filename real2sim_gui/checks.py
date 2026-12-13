"""Environment checks shown in the page: what the pipeline needs and whether this PC has it."""
import os
import shutil
import subprocess
from pathlib import Path

import agent


def _run(cmd, timeout=20, env=None):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, errors="replace", env=env)
        return p.returncode, (p.stdout + p.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return -1, f"{type(e).__name__}: {e}"


def item(key, label, ok, detail, hint="", need="required"):
    # need: required (no run without it) / quick (quick route) / metric (metric route) / optional
    return {"key": key, "label": label, "ok": bool(ok), "detail": detail, "hint": hint, "need": need}


def run_checks(settings):
    out = []
    claude = agent.find_claude(settings)
    if claude:
        code, txt = _run([claude, "--version"])
        out.append(item("claude", "Claude Code (claude)", code == 0, txt.splitlines()[0] if txt else claude,
                        "bash scripts/setup.sh"))
    else:
        out.append(item("claude", "Claude Code (claude)", False, "없음", "bash scripts/setup.sh  (Claude Code 설치 포함)"))
    a = agent.auth_state(settings)
    if a["mode"] == "login":
        detail = f"키 없음 · 이 PC의 claude 로그인 사용 ({a['method']})" if a["ready"] else "키 없음 · claude 로그인 안 됨"
    else:
        detail = f"{a['label']} {agent.Key.masked()}"
    out.append(item("key", "Claude 인증", a["ready"], detail,
                    "위쪽에 API 키(sk-ant-api...)나 구독 토큰(claude setup-token, sk-ant-oat...)을 넣거나, "
                    "터미널에서 claude auth login"))
    ok = (agent.R2W / "AGENTS.md").exists()
    rev = ""
    if ok:
        _, rev = _run(["git", "-C", str(agent.R2W), "rev-parse", "--short", "HEAD"])
    out.append(item("r2w", "Real2Worlds2Real 코드", ok, f"real2worlds2real @ {rev}" if ok else "서브모듈 비어 있음",
                    "git submodule update --init --depth 1 real2worlds2real"))
    py = agent.host_python()
    if py:
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(
            str(agent.R2W / p) for p in ("real2sim/src", "policy_development/src", "end_to_end/src")))
        code, txt = _run([py, "-c", "import real2sim_harness, calibrated_scene_reconstruction, pxr; print('ok')"], 60, env)
        out.append(item("venv", "호스트 Python 환경 (.venv)", code == 0 and txt.endswith("ok"),
                        "real2sim 패키지 OK" if code == 0 else txt[-300:], "bash scripts/setup.sh"))
    else:
        out.append(item("venv", "호스트 Python 환경 (.venv)", False, "없음", "bash scripts/setup.sh"))
    b = agent.find_blender(settings)
    if b:
        code, txt = _run([b, "--background", "--version"], 60)
        first = next((ln for ln in txt.splitlines() if ln.startswith("Blender")), txt[:120])
        out.append(item("blender", "Blender 4.5 LTS", code == 0 and "4.5" in first, first or b,
                        "bash scripts/setup.sh --blender", "quick"))
    else:
        out.append(item("blender", "Blender 4.5 LTS", False, "없음", "bash scripts/setup.sh --blender", "quick"))
    bw = shutil.which("bwrap")
    if bw:
        code, txt = _run([bw, "--unshare-user", "--ro-bind", "/", "/", "true"])
        out.append(item("bwrap", "bubblewrap (작업 격리)", code == 0, "동작함" if code == 0 else txt[-200:],
                        "사용자 네임스페이스 허용: sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0", "quick"))
    else:
        out.append(item("bwrap", "bubblewrap (작업 격리)", False, "없음", "sudo apt-get install -y bubblewrap", "quick"))
    if shutil.which("nvidia-smi"):
        code, txt = _run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"])
        out.append(item("gpu", "NVIDIA GPU", code == 0, txt.splitlines()[0] if code == 0 and txt else txt[-200:],
                        "NVIDIA 드라이버 설치", "quick"))
    else:
        out.append(item("gpu", "NVIDIA GPU", False, "nvidia-smi 없음", "NVIDIA 드라이버 설치 (RTX 계열 권장)", "quick"))
    rt = settings["isaac_runtime"]
    if agent.isaac_profile(settings) == "6.2":
        py = agent.isaac62_python()
        patched = bool(py) and agent.isaac62_patched()
        detail = (f"{agent.ISAAC62} (Isaac Sim {agent._isaac_version(py)})" + ("" if patched else ", 6.2 패치 미적용")
                  if py else "envs/isaac62 없음")
        out.append(item("isaac", "Isaac Sim 6.2 / Lab 3 (이 프로젝트 전용 envs/isaac62)", patched, detail,
                        "bash scripts/setup.sh --isaac62", "quick"))
    elif rt == "docker":
        if shutil.which("docker"):
            code, txt = _run(["docker", "image", "inspect", "--format", "{{.Id}}", settings["isaac_image"]])
            out.append(item("isaac", "Isaac Sim 5.1 / Lab 2.3 (docker)", code == 0,
                            settings["isaac_image"] + (" 있음" if code == 0 else " 없음"),
                            f"docker pull {settings['isaac_image']}  (NVIDIA Container Toolkit 필요)", "quick"))
        else:
            out.append(item("isaac", "Isaac Sim 5.1 / Lab 2.3 (docker)", False, "docker 없음",
                            "Docker + NVIDIA Container Toolkit 설치, 또는 설정에서 local 선택", "quick"))
    elif rt == "apptainer":
        p = Path(settings["isaac_image"]).expanduser()
        out.append(item("isaac", "Isaac Sim 5.1 / Lab 2.3 (apptainer)", p.is_file() and bool(shutil.which("apptainer")),
                        str(p), "apptainer pull containers/isaac-lab-2.3.0.sif docker://nvcr.io/nvidia/isaac-lab:2.3.0",
                        "quick"))
    else:
        root = Path(settings["isaaclab_root"] or "/nonexistent").expanduser()
        out.append(item("isaac", "Isaac Sim 5.1 / Lab 2.3 (local)", (root / "isaaclab.sh").is_file(),
                        str(root) if settings["isaaclab_root"] else "설정에서 Isaac Lab 경로 입력",
                        "Isaac Lab 2.3 설치 후 경로 입력", "quick"))
    rec = agent.recon_env()
    out.append(item("recon", "정밀 재구성 환경 (envs/recon)", bool(rec), "있음" if rec else "없음 (정밀 모드만 필요)",
                    "bash scripts/setup.sh --full  (약 30분, conda + GPU)", "metric"))
    ip = agent.isaac_python(settings)
    auto = "" if settings.get("isaac_python") else " (자동으로 찾음)"
    out.append(item("viewer", "결과 보기용 Isaac Sim", bool(ip) and Path(ip).is_file(),
                    (ip + auto) if ip else "이 PC에서 찾지 못함",
                    "설정의 '찾기' 버튼, 또는 Isaac Sim 설치 폴더의 python.sh 경로 입력", "optional"))
    return out


def ready(checks, route="quick"):
    """Missing items that block a run of this route."""
    needs = {"required"} | ({"quick"} if route in ("quick", "auto") else set()) | ({"metric"} if route == "metric" else set())
    if route == "metric":
        needs.add("quick")
    return [c for c in checks if c["need"] in needs and not c["ok"]]
