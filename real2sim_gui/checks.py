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


def run_checks(settings, deep=False):
    """deep: also import the metric environment's packages and test CUDA (slow; scripts/check.sh)."""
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
                    "GUI의 API 키 칸에 API 키(sk-ant-api...)나 구독 토큰(claude setup-token, sk-ant-oat...)을 넣거나, "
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
    out += isaac62_start(settings)
    rec = agent.recon_env()
    out.append(item("recon", "정밀 재구성 환경 (envs/recon)", bool(rec), "있음" if rec else "없음 (정밀 모드만 필요)",
                    "bash scripts/setup.sh --full  (약 30분, GPU 필요)", "metric"))
    out += metric_checks(deep)
    out += robot_checks(settings)
    ip = agent.isaac_python(settings)
    auto = "" if settings.get("isaac_python") else " (자동으로 찾음)"
    out.append(item("viewer", "결과 보기용 Isaac Sim", bool(ip) and Path(ip).is_file(),
                    (ip + auto) if ip else "이 PC에서 찾지 못함",
                    "설정의 '찾기' 버튼, 또는 Isaac Sim 설치 폴더의 python.sh 경로 입력", "optional"))
    return out


def hf_cached(repo, pattern="*.safetensors"):
    """True when a Hugging Face repo's weights are in this machine's hub cache (HF_HUB_CACHE / HF_HOME)."""
    hub = os.environ.get("HF_HUB_CACHE") or (Path(os.environ.get("HF_HOME", Path.home() / ".cache/huggingface")) / "hub")
    snaps = Path(hub).expanduser() / ("models--" + repo.replace("/", "--")) / "snapshots"
    return snaps.is_dir() and any(snaps.glob("*/" + pattern))


def isaac62_start(settings):
    """Whether setup_isaac62.sh saw Isaac Sim 6.2 start on this PC (it writes envs/isaac62/.start_ok)."""
    if agent.isaac_profile(settings) != "6.2" or not agent.isaac62_python():
        return []
    mark = agent.ISAAC62 / ".start_ok"
    return [item("isaac62start", "Isaac Sim 6.2 시작 확인", mark.is_file(),
                 f"{mark.read_text().strip()}에 정상 시작" if mark.is_file() else "setup에서 시작 확인을 통과하지 못함",
                 "bash scripts/setup.sh --isaac62  (마지막의 'isaac62 check passed' 확인)", "quick")]


def metric_checks(deep=False):
    """정밀 모드 (metric route): envs/recon, the MoGe fix, and the model weights a run needs before it starts."""
    py = agent.recon_env()
    if not py:
        return []   # the envs/recon item above already says how to install it
    r2s = agent.R2W / "real2sim"
    out = []
    if deep:
        code, txt = _run([py, "-c", "import torch, pytorch3d, nvdiffrast.torch, kaolin, gsplat, moge, transformers; "
                          "print('cuda', torch.cuda.is_available())"], 300)
        good = code == 0 and txt.endswith("cuda True")
        out.append(item("reconimp", "정밀 모드 패키지 (torch CUDA, pytorch3d, MoGe ...)", good,
                        txt.splitlines()[-1][-200:] if txt else "응답 없음",
                        "bash scripts/setup.sh --full", "metric"))
    patch = agent.ROOT / "patches/real2worlds2real-moge.patch"
    code, _ = _run(["git", "-C", str(agent.R2W), "apply", "-R", "--check", str(patch)])
    local = r2s / "checkpoints/moge-2-vitl-normal/model.pt"
    env = os.environ.get("REAL2SIM_MOGE_MODEL", "").strip()
    have = (env and Path(env).is_file()) or local.is_file() or hf_cached("microsoft/moge-2-vitl-normal", "model.pt")
    detail = (env if env and Path(env).is_file() else str(local) if local.is_file()
              else "Hugging Face 캐시" if have else "없음") + ("" if code == 0 else ", 모델 위치 패치 미적용")
    out.append(item("moge", "MoGe-2 가중치 (microsoft/moge-2-vitl-normal)", have and code == 0, detail,
                    "bash scripts/setup.sh --full  (안 받아지면 model.pt를 브라우저로 받아 "
                    f"{local} 에 저장)", "metric"))
    tex = r2s / "assets/polyhaven/textures"
    n_tex = sum(1 for d in tex.glob("*") if (d / "diff.jpg").is_file()) if tex.is_dir() else 0
    out.append(item("textures", "장면 재질 텍스처 (절차 생성 + Poly Haven)", n_tex > 0,
                    f"{n_tex}개" if n_tex else "없음 (materials 단계에서 멈춤)",
                    "bash scripts/setup_assets.sh  (인터넷이 안 되면 --offline)", "metric"))
    sam3 = hf_cached("facebook/sam3")
    out.append(item("sam3", "SAM 3 가중치 (facebook/sam3, 승인 필요)", sam3, "Hugging Face 캐시에 있음" if sam3 else "없음",
                    "huggingface.co/facebook/sam3 에서 접근 요청 → "
                    f"{r2s}/envs/recon/bin/hf auth login → bash scripts/setup.sh --full", "metric"))
    s3d = (r2s / "third_party/sam-3d-objects/checkpoints/hf/pipeline.yaml").is_file()
    out.append(item("sam3d", "SAM 3D Objects 가중치 (facebook/sam-3d-objects, 승인 필요)", s3d, "있음" if s3d else "없음",
                    "huggingface.co/facebook/sam-3d-objects 에서 접근 요청 → hf auth login → bash scripts/setup.sh --full",
                    "metric"))
    return out


def robot_checks(settings):
    """Robot USDs built ahead of time (real2sim/assets/robots/built/<id>/<id>.usd). A run builds a missing one itself,
    which needs Isaac Sim, so a missing USD is where a run on a PC without a working Isaac Sim stops."""
    out = []
    built = agent.R2W / "real2sim/assets/robots/built"
    hint = ("bash scripts/setup.sh --isaac62  (마지막에 rby1, rby1_dg5f USD를 빌드)" if agent.isaac_profile(settings) == "6.2"
            else "작업 중 에이전트가 Isaac Sim 5.1로 빌드 (5.1이 안 뜨는 PC는 bash scripts/setup.sh --isaac62)")
    for rid in agent.custom_robots():
        usd = built / rid / f"{rid}.usd"
        out.append(item(f"robot_{rid}", f"로봇 USD: {rid}", usd.is_file(),
                        str(usd.relative_to(agent.R2W)) if usd.is_file() else "아직 빌드 안 됨 (작업 중 Isaac Sim으로 빌드)",
                        hint, "optional"))
    return out


NEED_KO = {"required": "필수", "quick": "필요", "metric": "정밀 모드", "optional": "선택"}


def report(route="metric", deep=True):
    """Terminal summary (scripts/check.sh, end of setup.sh). Returns the number of missing items for `route`."""
    settings = agent.load_settings()
    res = run_checks(settings, deep=deep)
    tty = os.isatty(1)
    col = (lambda c, t: f"\033[{c}m{t}\033[0m") if tty else (lambda c, t: t)
    print(f"Isaac Sim 버전: {agent.isaac_profile(settings)}  (설정 > Isaac Sim 버전)")
    for c in res:
        mark = col("32", "OK ") if c["ok"] else col("31" if c["need"] in ("required", "quick") else "33", "없음")
        print(f"  {mark} {c['label']} [{NEED_KO.get(c['need'], '')}]  {c['detail']}")
    miss = ready(res, route)
    later = [c for c in res if not c["ok"] and c not in miss]
    print()
    if miss:
        print(col("1;31", f"{'정밀 모드' if route == 'metric' else '빠른 모드'} 실행 전에 해결할 것 {len(miss)}개:"))
        for i, c in enumerate(miss, 1):
            print(f"  {i}. {c['label']}\n     → {c['hint']}")
    else:
        print(col("1;32", f"{'정밀 모드' if route == 'metric' else '빠른 모드'} 실행에 필요한 것이 모두 있습니다."))
    if later:
        print("참고 (없어도 실행은 됨):")
        for c in later:
            print(f"  - {c['label']}: {c['hint']}")
    return len(miss)


def ready(checks, route="quick"):
    """Missing items that block a run of this route."""
    needs = {"required"} | ({"quick"} if route in ("quick", "auto") else set()) | ({"metric"} if route == "metric" else set())
    if route == "metric":
        needs.add("quick")
    return [c for c in checks if c["need"] in needs and not c["ok"]]


if __name__ == "__main__":
    import argparse
    import sys
    ap = argparse.ArgumentParser(description="이 PC에 작업 실행에 필요한 것이 다 있는지 점검합니다 (GUI의 환경 점검과 같음).")
    ap.add_argument("--route", choices=("quick", "metric"), default="metric",
                    help="어느 모드 기준으로 부족한 것을 셀지 (기본: metric = 정밀 모드)")
    ap.add_argument("--fast", action="store_true", help="정밀 모드 패키지 import 검사 생략")
    a = ap.parse_args()
    sys.exit(1 if report(a.route, deep=not a.fast) else 0)
