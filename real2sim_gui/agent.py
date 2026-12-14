"""Runs of the Real2Worlds2Real pipeline driven by a headless Claude Code agent.

A run is one folder `runs/<id>/`:
    run.json        request, status, Claude session id, cost and turn count
    input/          the uploaded / copied videos and photos (unchanged)
    prompt.md       the exact prompt given to the agent (first turn) and follow-ups appended
    stream.jsonl    the raw `claude -p --output-format stream-json` lines (API key redacted)
    events.jsonl    compact events shown in the page
    harness/        `--runs` parent of real2sim-harness tasks
    work/           agent scratch (frames, scripts)
    output/         deliverables: scene.usdz, previews/, summary.md, result.json, BLOCKED.md
The API key lives only in this process's memory (or ~/.config/real2sim_gui/anthropic_key, mode 600, if the person
asks to remember it); it is passed to the agent through its environment and redacted from every log line.
"""
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import threading
import time
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
R2W = ROOT / "real2worlds2real"
RUNS = ROOT / "runs"
UPLOADS = RUNS / "_uploads"
SETTINGS_FILE = ROOT / "settings.json"
KEY_FILE = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "real2sim_gui" / "anthropic_key"

# "default" passes no --model: Claude Code uses the model its own login or settings pick (a company gateway or a
# plan may not serve every name). The aliases resolve to the latest model of that family for the account.
MODELS = [
    ("default", "Claude Code 기본 모델 (권장, 계정에 맞게 자동)"),
    ("opus", "Opus 최신"),
    ("fable", "Fable 최신"),
    ("sonnet", "Sonnet 최신 (저렴)"),
    ("haiku", "Haiku 최신 (가장 저렴, 품질 낮음)"),
    ("claude-opus-5-5", "claude-opus-5-5 (이름 고정)"),
    ("claude-sonnet-5-5", "claude-sonnet-5-5 (이름 고정)"),
]


def model_args(model):
    return [] if not model or model == "default" else ["--model", model]


BUILTIN_ROBOTS = [
    ("vega_1p_sharpa", "Dexmate Vega 1P + Sharpa 손 (저장소 기본)"),
    ("franka_panda", "Franka Panda"),
    ("ur10e", "Universal Robots UR10e"),
    ("unitree_g1", "Unitree G1"),
    ("none", "로봇 없음 (환경만)"),
]
CUSTOM_ROBOTS_DIR = ROOT / "robots"


def custom_robots():
    """Robots added to this repository: robots/<id>/robot.json + URDF + meshes (see robots/README.md)."""
    out = {}
    for f in sorted(CUSTOM_ROBOTS_DIR.glob("*/robot.json")):
        try:
            d = json.loads(f.read_text("utf-8"))
            urdf = (f.parent / d["urdf"]).resolve()
            if urdf.is_file() and re.fullmatch(r"[a-z0-9_]+", d["id"]):
                out[d["id"]] = dict(d, dir=str(f.parent), urdf_path=str(urdf))
        except (OSError, ValueError, KeyError):
            pass
    return out


def robot_choices():
    custom = custom_robots()
    return [(k, v["label"] + " · 추가된 URDF") for k, v in custom.items()] + BUILTIN_ROBOTS


def install_robot_spec(robot_id):
    """Write the robot's spec (real2sim configs/robots/<id>.json) with absolute paths, so `--robots <id>` finds it."""
    r = custom_robots()[robot_id]
    spec = json.loads(json.dumps(r.get("spec") or {"name": robot_id, "urdf": {"body": "{urdf}"}}))
    spec["name"] = robot_id
    spec.setdefault("urdf", {})["body"] = r["urdf_path"]
    dst = R2W / "real2sim/configs/robots" / f"{robot_id}.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    _write_json(dst, spec)
    if r.get("scale_refs"):   # URDF-derived part widths for twin.json scale `robot_parts` (recon.multiview)
        refs = json.loads((Path(r["dir"]) / r["scale_refs"]).read_text("utf-8"))
        _write_json(dst.parent / "scale_refs" / f"{robot_id}.json", refs)
    return dst


ISAAC51_NOTE = ("Upstream default. Robot USDs: `tools/run_isaac.sh apps/robot_build.py <spec>` with the Isaac Sim 5.1 "
                "python named in `real2sim/.env.local` (ISAAC_RUNTIME / ISAAC_PYTHON).")
ISAAC62_NOTE = """The person chose Isaac Sim 6.2 in the GUI (on their PC Isaac Sim 5.1's RTX renderer crashes at start
  with the installed NVIDIA driver while 6.2 runs), so this run uses the upstream 6.2 profile. Do not switch back to 5.1,
  do not ask for a driver change, and do not install another Isaac Sim.
  - Isaac Sim 6.2.0.0 + Isaac Lab 3.0.0 are pip-installed in `{env}` (Python 3.12). Already set in your environment:
    `REAL2SIM_ISAAC_PROFILE=6.2`, `REAL2SIM_SIM_RUNTIME=local`, `REAL2SIM_ISAACLAB_ROOT={env}/isaaclab`
    (for `scripts/run_isaac_lab3.sh`), `ISAAC_RUNTIME=host`, `ISAAC_PYTHON={env}/bin/python` (for
    `tools/run_isaac.sh`, also written to a marked block at the end of `real2sim/.env.local`; keep that block last).
  - The GUI's Isaac Sim 6.2 patch on this checkout (patches/real2worlds2real-isaac62.patch): {patched}. With it,
    `apps/robot_build.py` uses the 6.x URDF importer (same USD layout as 5.1; URDF capsules become a cylinder and two
    spheres), and the simulator-version checks (`calibrated_scene_reconstruction.core.sim_profile`) require Isaac Sim
    6.2 evidence instead of 5.1. Every other check is unchanged; never bypass one.
  - Isaac Sim 6.x keeps the 5.x core API (`isaacsim.core.api`, `isaacsim.core.prims`, `isaacsim.core.utils`) as
    deprecated extensions, enabled by default; the deprecation warnings are expected. If an app fails on a 6.x API
    change, port that call to the 6.2 API with the smallest change, record it in `{run}/output/decisions.md`, and
    keep going. Isaac Sim 6.2 ships agent guides at `{env}/lib/python3.12/site-packages/isaacsim/skills/`
    (e.g. `isaac-sim-migration`, `urdf-mjcf-to-usd-conversion`).
  - Not available on 6.2 here: the PhysX particle-cloth scene route and NuRec volume backgrounds (5.1 only upstream);
    Gaussian backgrounds use `particle_field`."""
GOALS = [("scene", "장면 전체"), ("object", "물체 하나")]
ROUTES = [("auto", "자동"), ("quick", "빠른 (Blender 모델링 + Isaac Sim)"),
          ("metric", "정밀 (미터 단위, 로봇 배치, GPU 재구성 환경 필요)")]
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic"}
USD_EXT = {".usd", ".usda", ".usdc", ".usdz"}
# Claude Code tools the agent may use without asking (headless: an unlisted tool is denied, never prompted).
ALLOWED_TOOLS = ["Bash", "Read", "Write", "Edit", "MultiEdit", "Glob", "Grep", "LS", "TodoWrite", "Task",
                 "NotebookEdit", "WebFetch", "WebSearch"]
DEFAULT_SETTINGS = {
    "model": "default",
    "blender": "",              # empty: auto (real2sim/third_party/blender/current/blender, then PATH)
    "isaac_profile": "auto",    # auto | 5.1 | 6.2 (auto: 6.2 when envs/isaac62 exists, else 5.1)
    "isaac_runtime": "docker",  # docker | apptainer | local (Isaac Sim 5.1 only)
    "isaac_image": "nvcr.io/nvidia/isaac-lab:2.3.0",
    "isaaclab_root": "",
    "isaac_python": "",         # Isaac Sim python.sh (or a python with the isaacsim package) used to open results
    "isaac_view": "auto",       # auto | window | stream (auto: stream when the GUI runs in an SSH login or has no DISPLAY)
    "claude": "",               # empty: `claude` on PATH or ~/.local/bin/claude
    "max_budget_usd": 30,       # --max-budget-usd per agent launch; 0 = no limit
}


def load_settings():
    s = dict(DEFAULT_SETTINGS)
    try:
        s.update({k: v for k, v in json.loads(SETTINGS_FILE.read_text("utf-8")).items() if k in DEFAULT_SETTINGS})
    except (OSError, ValueError):
        pass
    if s["model"] not in dict(MODELS):   # a name from an older version
        s["model"] = "default"
    return s


def save_settings(new):
    s = load_settings()
    for k, v in new.items():
        if k not in DEFAULT_SETTINGS:
            continue
        if k == "max_budget_usd":
            v = max(0.0, min(float(v or 0), 10000.0))
        elif k == "isaac_runtime" and v not in ("docker", "apptainer", "local"):
            raise ValueError("isaac_runtime")
        elif k == "isaac_profile" and v not in ("auto", "5.1", "6.2"):
            raise ValueError("isaac_profile")
        elif k == "isaac_view" and v not in ("auto", "window", "stream"):
            raise ValueError("isaac_view")
        elif k == "model" and v not in dict(MODELS):
            raise ValueError("model")
        else:
            v = str(v).strip()
        s[k] = v
    tmp = SETTINGS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, indent=2, ensure_ascii=False), "utf-8")
    tmp.replace(SETTINGS_FILE)
    return s


def find_blender(s):
    for cand in (s.get("blender"), str(R2W / "real2sim/third_party/blender/current/blender"), shutil.which("blender")):
        if cand and Path(cand).is_file() and os.access(cand, os.X_OK):
            return str(Path(cand))
    return None


def find_claude(s):
    for cand in (s.get("claude"), shutil.which("claude"), str(Path.home() / ".local/bin/claude"),
                 str(ROOT / ".tools/bin/claude")):
        if cand and Path(cand).is_file() and os.access(cand, os.X_OK):
            return str(Path(cand))
    return None


def host_python():
    p = ROOT / ".venv/bin/python"
    return str(p) if p.exists() else None


def recon_env():
    p = R2W / "real2sim/envs/recon/bin/python"
    return str(p) if p.exists() else None


# ---------------------------------------------------------------- API key

class Key:
    value = ""

    @classmethod
    def load(cls):
        if os.environ.get("ANTHROPIC_API_KEY"):
            cls.value = os.environ["ANTHROPIC_API_KEY"].strip()
        elif KEY_FILE.is_file():
            cls.value = KEY_FILE.read_text("utf-8").strip()

    @classmethod
    def set(cls, key, remember):
        key = (key or "").strip()
        if key and not re.fullmatch(r"[A-Za-z0-9_\-]{20,300}", key):
            raise ValueError("키 형식이 아닙니다 (API 키 sk-ant-api... 또는 구독 토큰 sk-ant-oat...).")
        cls.value = key
        if remember and key:
            KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
            os.chmod(KEY_FILE.parent, 0o700)
            fd = os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w") as f:
                f.write(key)
        elif not remember and KEY_FILE.exists():
            KEY_FILE.unlink()

    @classmethod
    def masked(cls):
        v = cls.value
        return (v[:7] + "…" + v[-4:]) if len(v) > 12 else ("설정됨" if v else "")

    @classmethod
    def is_token(cls):
        """A Claude subscription token from `claude setup-token` (sk-ant-oat...), not a Console API key."""
        return cls.value.startswith("sk-ant-oat")

    @classmethod
    def redact(cls, text):
        return text.replace(cls.value, "[API_KEY]") if cls.value and len(cls.value) > 8 else text


# Auth modes. api_key: Console API key, `claude --bare` (strictly ANTHROPIC_API_KEY). token: subscription token from
# `claude setup-token`, passed as CLAUDE_CODE_OAUTH_TOKEN. login: no key in the GUI, the `claude` login already on
# this PC (`claude auth login`, Pro/Max/Team/Enterprise account). --bare never reads OAuth, so the last two run without it.
AUTH_LABELS = {"api_key": "API 키", "token": "구독 토큰", "login": "Claude 로그인"}
_login_cache = {"t": 0.0, "v": None}


def auth_mode():
    if not Key.value:
        return "login"
    return "token" if Key.is_token() else "api_key"


def login_status(settings, fresh=False):
    """`claude auth status --json` without our key: (logged in, auth method). Cached for 15 s."""
    if not fresh and _login_cache["v"] is not None and time.time() - _login_cache["t"] < 15:
        return _login_cache["v"]
    v = (False, "")
    claude = find_claude(settings)
    if claude:
        env = {k: x for k, x in os.environ.items() if k != "ANTHROPIC_API_KEY"}
        try:
            out = subprocess.run([claude, "auth", "status", "--json"], env=env, capture_output=True, text=True,
                                 timeout=20, stdin=subprocess.DEVNULL).stdout
            j = json.loads(out[out.find("{"):] or "{}")
            v = (bool(j.get("loggedIn")), str(j.get("authMethod") or ""))
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    _login_cache.update(t=time.time(), v=v)
    return v


def auth_state(settings):
    mode = auth_mode()
    d = {"mode": mode, "label": AUTH_LABELS[mode], "ready": True, "method": ""}
    if mode == "login":
        d["ready"], d["method"] = login_status(settings)
    return d


def isolation_flags(mode):
    """API key: --bare. Token: skip the person's user-level settings (hooks, plugins). Login: keep them, because the
    login itself can live there (apiKeyHelper or env in ~/.claude/settings.json, e.g. a company setup), and without
    them `claude -p` says "Not logged in" although `claude auth status` says logged in."""
    return {"api_key": ["--bare"], "token": ["--setting-sources", "project,local"]}.get(mode, [])


def _verify_with_claude(settings, mode, key):
    """Token or login: one tiny headless call (`claude -p`, no tools) is the only reliable check."""
    claude = find_claude(settings)
    if not claude:
        return False, "Claude Code(claude 명령)가 없습니다.", []
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    if mode == "token":
        env["CLAUDE_CODE_OAUTH_TOKEN"] = key
    try:
        p = subprocess.run([claude, "-p", "Reply with the single word OK.", "--output-format", "json",
                            *model_args(settings.get("model")), "--tools", "", *isolation_flags(mode),
                            "--strict-mcp-config", "--no-session-persistence"],
                           env=env, cwd=str(ROOT), capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
        j = json.loads(p.stdout[p.stdout.find("{"):] or "{}")
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        return False, f"확인 실패: {type(e).__name__}: {e}", []
    if p.returncode == 0 and not j.get("is_error"):
        return True, ("구독 토큰 확인됨" if mode == "token" else "Claude 로그인 확인됨") + " (짧은 테스트 호출 성공)", []
    msg = Key.redact(str(j.get("result") or p.stdout or p.stderr).strip())[:300]
    hint = "토큰을 다시 만드세요: claude setup-token" if mode == "token" else "터미널에서 claude auth login 으로 다시 로그인하세요"
    if "model" in msg.lower():
        return False, f"모델 문제: {msg} · 설정의 모델을 'Claude Code 기본 모델'로 바꿔 보세요.", []
    return False, f"인증 실패: {msg} · {hint}", []


def verify_key(key=None, settings=None):
    """Check the credentials the next run will use. Returns (ok, message, model ids)."""
    import urllib.error
    import urllib.request
    settings = settings or load_settings()
    key = (key or Key.value).strip()
    if not key:
        ok, method = login_status(settings, fresh=True)
        if not ok:
            return False, "키가 없고 이 PC의 claude도 로그인되어 있지 않습니다. 터미널에서 claude auth login 을 하거나 키를 넣으세요.", []
        return _verify_with_claude(settings, "login", "")
    if key.startswith("sk-ant-oat"):
        return _verify_with_claude(settings, "token", key)
    req = urllib.request.Request("https://api.anthropic.com/v1/models?limit=100",
                                 headers={"x-api-key": key, "anthropic-version": "2023-06-01"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            ids = [m.get("id", "") for m in json.loads(r.read()).get("data", [])]
        return True, f"키 확인됨 (모델 {len(ids)}개 사용 가능)", ids
    except urllib.error.HTTPError as e:
        msg = {401: "키가 올바르지 않습니다 (401).", 403: "이 키로는 권한이 없습니다 (403)."}.get(e.code, f"HTTP {e.code}")
        return False, msg, []
    except Exception as e:  # noqa: BLE001 - network problems are shown in the page
        return False, f"Anthropic API에 연결하지 못했습니다: {type(e).__name__}: {e}", []


# ---------------------------------------------------------------- runs

def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def _slug(text):
    s = re.sub(r"[^A-Za-z0-9가-힣_-]+", "_", text.strip())[:40].strip("_")
    return s or "run"


def _write_json(path, data):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), "utf-8")
    tmp.replace(path)


def safe_child(base, rel):
    p = (base / rel).resolve()
    if p != base.resolve() and base.resolve() not in p.parents:
        raise ValueError("허용되지 않은 경로")
    return p


def summarize_tool(name, inp):
    """One line for a tool call."""
    if not isinstance(inp, dict):
        return str(inp)[:300]
    for k in ("command", "file_path", "pattern", "path", "url", "query", "description", "prompt"):
        if inp.get(k):
            return str(inp[k]).replace("\n", " ⏎ ")[:400]
    return json.dumps(inp, ensure_ascii=False)[:300]


def _result_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        out = []
        for c in content:
            if isinstance(c, dict) and c.get("type") == "text":
                out.append(c.get("text", ""))
            elif isinstance(c, dict) and c.get("type") == "image":
                out.append("[이미지]")
        return "\n".join(out)
    return str(content)


def parse_stream_line(line):
    """Map one stream-json line to (meta updates, list of page events). Non-JSON lines become log events."""
    line = line.rstrip("\n")
    if not line.strip():
        return {}, []
    try:
        msg = json.loads(line)
    except ValueError:
        return {}, [{"k": "log", "text": line[:2000]}]
    meta, events = {}, []
    t = msg.get("type")
    if msg.get("session_id"):
        meta["session_id"] = msg["session_id"]
    if t == "system" and msg.get("subtype") == "init":
        meta["model_used"] = msg.get("model", "")
        events.append({"k": "sys", "text": f"에이전트 시작 (모델 {msg.get('model', '?')}, 도구 {len(msg.get('tools', []))}개)"})
    elif t == "system" and msg.get("subtype") == "api_retry":
        events.append({"k": "sys", "err": True, "text": f"API 재시도 {msg.get('attempt')}: "
                       f"{msg.get('error_status', '')} {msg.get('error', '')}".strip()})
    elif t == "assistant":
        m = msg.get("message", {})
        usage = m.get("usage") or {}
        if usage:
            meta["_usage"] = usage
        for c in m.get("content", []) or []:
            if c.get("type") == "text" and c.get("text", "").strip():
                events.append({"k": "say", "text": c["text"].strip()[:8000]})
            elif c.get("type") == "tool_use":
                events.append({"k": "tool", "name": c.get("name", "?"), "id": c.get("id", ""),
                               "text": summarize_tool(c.get("name"), c.get("input"))})
    elif t == "user":
        for c in (msg.get("message", {}).get("content") or []):
            if isinstance(c, dict) and c.get("type") == "tool_result":
                txt = _result_text(c.get("content")).strip()
                events.append({"k": "result", "id": c.get("tool_use_id", ""), "err": bool(c.get("is_error")),
                               "text": (txt[:1500] + (" …" if len(txt) > 1500 else ""))})
    elif t == "result":
        meta["cost_usd"] = msg.get("total_cost_usd")
        meta["turns"] = msg.get("num_turns")
        meta["final_error"] = bool(msg.get("is_error"))
        text = msg.get("result") or msg.get("subtype", "")
        events.append({"k": "end", "err": bool(msg.get("is_error")), "text": str(text)[:8000]})
    return meta, events


class Run:
    def __init__(self, folder):
        self.dir = Path(folder)
        self.meta = json.loads((self.dir / "run.json").read_text("utf-8"))
        self.proc = None
        self.lock = threading.RLock()
        self.events = []
        ev = self.dir / "events.jsonl"
        if ev.exists():
            for line in ev.read_text("utf-8").splitlines():
                try:
                    self.events.append(json.loads(line))
                except ValueError:
                    pass
        if self.meta.get("status") == "running":  # the GUI was closed while the agent ran
            self.meta["status"] = "stopped"
            self.save()

    @property
    def id(self):
        return self.meta["id"]

    def save(self):
        _write_json(self.dir / "run.json", self.meta)

    def add_event(self, e):
        e = dict(e, i=len(self.events), ts=time.strftime("%H:%M:%S"))
        e["text"] = Key.redact(e.get("text", ""))
        self.events.append(e)
        with open(self.dir / "events.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")

    def summary(self):
        m = self.meta
        return {"id": m["id"], "name": m["name"], "status": m.get("status"), "created": m.get("created"),
                "cost_usd": m.get("cost_usd"), "turns": m.get("turns"), "result": m.get("result_status")}

    def outputs(self):
        out = self.dir / "output"
        files = []
        if out.exists():
            for p in sorted(out.rglob("*")):
                if p.is_file() and len(files) < 400:
                    files.append({"rel": str(p.relative_to(self.dir)), "size": p.stat().st_size,
                                  "kind": kind_of(p)})
        # USD files the harness produced but the agent has not copied yet
        extra = []
        hz = self.dir / "harness"
        if hz.exists():
            for p in sorted(hz.rglob("*")):
                if p.suffix.lower() in USD_EXT and p.is_file() and len(extra) < 50:
                    extra.append({"rel": str(p.relative_to(self.dir)), "size": p.stat().st_size, "kind": "usd"})
        texts = {}
        for name in ("summary.md", "BLOCKED.md", "decisions.md", "result.json"):
            p = out / name
            if p.is_file():
                texts[name] = p.read_text("utf-8", errors="replace")[:20000]
        return {"files": files, "harness_usd": extra, "texts": texts}

    def state(self, since=0):
        return {"run": dict(self.meta, running=self.running()), "events": self.events[since:],
                "n_events": len(self.events), "outputs": self.outputs(),
                "inputs": [str(p.relative_to(self.dir)) for p in sorted((self.dir / "input").glob("*"))]}

    def running(self):
        return self.proc is not None and self.proc.poll() is None


def kind_of(p):
    s = p.suffix.lower()
    if s in USD_EXT:
        return "usd"
    if s in IMAGE_EXT:
        return "image"
    if s in VIDEO_EXT:
        return "video"
    if s in (".md", ".txt", ".json", ".log"):
        return "text"
    return "file"


class Manager:
    def __init__(self):
        RUNS.mkdir(parents=True, exist_ok=True)
        self.runs = {}
        for f in sorted(RUNS.glob("*/run.json")):
            try:
                r = Run(f.parent)
                self.runs[r.id] = r
            except (OSError, ValueError, KeyError):
                pass

    def list(self):
        return sorted((r.summary() for r in self.runs.values()), key=lambda s: s["created"] or "", reverse=True)

    def get(self, rid):
        if rid not in self.runs:
            raise ValueError("알 수 없는 작업")
        return self.runs[rid]

    # -- creation
    def create(self, req, settings):
        videos = [Path(v).expanduser() for v in req.get("videos", []) if str(v).strip()]
        if not videos:
            raise ValueError("영상(또는 사진)을 하나 이상 넣어 주세요.")
        for v in videos:
            if not v.is_file():
                raise ValueError(f"파일이 없습니다: {v}")
            if v.suffix.lower() not in VIDEO_EXT | IMAGE_EXT:
                raise ValueError(f"영상/사진 파일이 아닙니다: {v.name}")
        task = (req.get("task") or "").strip()
        if not task:
            raise ValueError("무엇을 시뮬레이션할지 설명을 적어 주세요.")
        robot = req.get("robot", "vega_1p_sharpa")
        goal = req.get("goal", "scene")
        route = req.get("route", "auto")
        if robot not in dict(robot_choices()) or goal not in dict(GOALS) or route not in dict(ROUTES):
            raise ValueError("robot / goal / route")
        rid = time.strftime("%Y%m%d-%H%M%S") + "-" + _slug(req.get("name") or videos[0].stem)
        d = RUNS / rid
        for sub in ("input", "harness", "work", "output/previews"):
            (d / sub).mkdir(parents=True, exist_ok=True)
        stored = []
        for v in videos:
            dst = d / "input" / v.name
            n = 1
            while dst.exists():
                dst = d / "input" / f"{v.stem}_{n}{v.suffix}"
                n += 1
            if UPLOADS in v.resolve().parents:
                shutil.move(str(v), dst)   # an upload belongs to this run now
            else:
                shutil.copy2(v, dst)       # keep the person's original where it is
            stored.append(dst.name)
        meta = {"id": rid, "name": (req.get("name") or videos[0].stem).strip()[:80], "created": _now(),
                "status": "ready", "request": {"videos": stored, "task": task, "robot": robot, "goal": goal,
                                               "route": route, "metric_scale": bool(req.get("metric_scale")),
                                               "scale_ref": req.get("scale_ref") if req.get("scale_ref") in SCALE_NOTES
                                               else "auto",
                                               "extra": (req.get("extra") or "").strip()},
                "model": settings["model"], "session_id": None, "cost_usd": None, "turns": None,
                "cost_total": 0.0}
        _write_json(d / "run.json", meta)
        r = Run(d)
        self.runs[rid] = r
        return r

    # -- agent process
    def build_prompt(self, r, settings):
        q = r.meta["request"]
        tpl = (HERE / "prompt_template.md").read_text("utf-8")
        profile = isaac_profile(settings)
        runner = write_scene_runner(r.dir, profile)
        if profile == "6.2":
            rt = "local"
            rt_detail = (f"Isaac Sim 6.2 + Isaac Lab 3.0 pip-installed in this GUI repository's own environment "
                         f"`{ISAAC62}`; `REAL2SIM_ISAACLAB_ROOT={ISAAC62 / 'isaaclab'}`")
        else:
            rt = settings["isaac_runtime"]
            rt_detail = {"docker": f"image {settings['isaac_image']}", "apptainer": f"image {settings['isaac_image']}",
                         "local": f"Isaac Lab at {settings['isaaclab_root'] or '(not set)'}"}[rt]
        require = []
        approx = q.get("scale_ref") == "approx"
        if q.get("metric_scale") and not approx:
            require.append("metric_scale")
        if q["robot"] != "none":
            require.append("robot_placed (only with the metric route)")
        return tpl.format(
            scale_note=scale_note(q.get("scale_ref", "auto")),
            r2w=R2W, run=r.dir, videos=", ".join(f"`{r.dir / 'input' / v}`" for v in q["videos"]),
            task=q["task"], robot=self.robot_text(q["robot"]),
            goal={"scene": "scene (a whole interactive scene twin)", "object": "object (one editable object twin)"}[q["goal"]],
            route=q["route"], require=", ".join(require) or "none", extra=q.get("extra") or "none",
            python=host_python() or "python3 (no .venv found: run scripts/setup.sh)",
            blender=find_blender(settings) or "NOT FOUND (run scripts/setup.sh --blender)",
            runtime=rt, runtime_detail=rt_detail, scene_runner=runner, profile=profile,
            isaac_note=ISAAC62_NOTE.format(env=ISAAC62, run=r.dir, patched="applied" if isaac62_patched() else
                                           "NOT applied: run `bash scripts/setup.sh --isaac62` (BLOCKED otherwise)")
            if profile == "6.2" else ISAAC51_NOTE,
            recon_env=recon_env() or "not installed (metric route unavailable; scripts/setup.sh --full)",
            textures=texture_note(), gui=ROOT)

    def robot_text(self, rid):
        custom = custom_robots()
        if rid not in custom:
            return dict(BUILTIN_ROBOTS).get(rid, rid) + f" (`{rid}`, bundled with the repository: real2sim/assets/robots)"
        r = custom[rid]
        spec = install_robot_spec(rid)
        return (f"{r['label']} (`{rid}`). Not part of the upstream inventory: the person added it to the GUI repository. "
                f"URDF: `{r['urdf_path']}` (meshes relative to it). {r.get('description', '')} "
                f"Robot spec for calibrated_scene_reconstruction (body = that URDF): `{spec}`, so `--robots {rid}` and "
                f"`load_spec('{rid}')` resolve it. Its base, drives, home and grasp values are estimates (see `_note`); "
                f"joint names and geometry are from the official model. If the robot is visible in the capture, use "
                f"this model for robot calibration and placement, never reconstruct it as a scene object.")

    def agent_env(self, settings):
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME", "OPENAI_API_KEY")}
        mode = auth_mode()
        env.pop("ANTHROPIC_API_KEY", None)   # it would win over a subscription login
        if mode == "api_key":
            env["ANTHROPIC_API_KEY"] = Key.value
        elif mode == "token":
            env["CLAUDE_CODE_OAUTH_TOKEN"] = Key.value
        env["ASTRA_REPO"] = str(R2W)
        env["PYTHONPATH"] = os.pathsep.join(str(R2W / p) for p in ("real2sim/src", "policy_development/src", "end_to_end/src"))
        paths = [str(R2W / "bin")]
        if (ROOT / ".venv/bin").exists():
            paths.append(str(ROOT / ".venv/bin"))
            env["VIRTUAL_ENV"] = str(ROOT / ".venv")
        b = find_blender(settings)
        if b:
            paths.append(str(Path(b).parent))
            env["BLENDER"] = b
        env["PATH"] = os.pathsep.join(paths + [env.get("PATH", "")])
        profile = isaac_profile(settings)
        env["REAL2SIM_ISAAC_PROFILE"] = profile
        if profile == "6.2":   # this repository's envs/isaac62 for both upstream launchers
            env["REAL2SIM_SIM_RUNTIME"] = "local"
            env["REAL2SIM_ISAACLAB_ROOT"] = str(ISAAC62 / "isaaclab")
            env["ISAAC_RUNTIME"] = "host"
            env["ISAAC_PYTHON"] = str(ISAAC62 / "bin/python")
            env["OMNI_KIT_ACCEPT_EULA"] = "YES"
            env["ACCEPT_EULA"] = "Y"
            env.pop("REAL2SIM_ISAAC_IMAGE", None)
        else:
            env["REAL2SIM_SIM_RUNTIME"] = settings["isaac_runtime"]
            if settings["isaac_runtime"] in ("docker", "apptainer") and settings["isaac_image"]:
                env["REAL2SIM_ISAAC_IMAGE"] = settings["isaac_image"]
            if settings["isaaclab_root"]:
                env["REAL2SIM_ISAACLAB_ROOT"] = settings["isaaclab_root"]
        env.setdefault("DISABLE_AUTOUPDATER", "1")
        return env

    def start(self, rid, settings, followup=None, scale_ref=None):
        r = self.get(rid)
        with r.lock:
            if r.running():
                raise ValueError("이미 실행 중입니다.")
            claude = find_claude(settings)
            if not claude:
                raise ValueError("Claude Code(claude 명령)가 없습니다. bash scripts/setup.sh 를 실행하세요.")
            mode = auth_mode()
            if mode == "login" and not login_status(settings, fresh=True)[0]:
                raise ValueError("인증 정보가 없습니다. 위쪽에 API 키나 구독 토큰을 넣거나, "
                                 "이 PC의 터미널에서 claude auth login 으로 로그인하세요.")
            if not (R2W / "AGENTS.md").exists():
                raise ValueError("real2worlds2real 서브모듈이 비어 있습니다. bash scripts/setup.sh 를 실행하세요.")
            resume = r.meta.get("session_id") if followup is not None else None
            if followup is not None and not resume:
                raise ValueError("이어갈 세션이 없습니다. 처음부터 실행하세요.")
            if scale_ref is not None and scale_ref not in SCALE_NOTES:
                raise ValueError("크기 기준")
            if followup is not None:
                prompt = followup_text(followup, scale_ref, r.dir)
                if scale_ref:
                    r.meta["request"]["scale_ref"] = scale_ref
            else:
                prompt = self.build_prompt(r, settings)
            sync_env_local(isaac_profile(settings))
            with open(r.dir / "prompt.md", "a", encoding="utf-8") as f:
                f.write(f"\n\n<!-- {_now()} {'follow-up' if resume else 'start'} -->\n\n{prompt}\n")
            model = settings["model"]
            # API key: --bare, auth strictly by ANTHROPIC_API_KEY, none of the person's own hooks, plugins, MCP
            # servers or CLAUDE.md files leak into the run. Subscription (token / login): --bare never reads OAuth, so
            # skip the user-level settings (their hooks and plugins) and MCP servers instead.
            iso = isolation_flags(mode)
            cmd = [claude, *iso, "--strict-mcp-config", "-p", prompt, "--output-format", "stream-json", "--verbose",
                   *model_args(model),
                   "--permission-mode", "acceptEdits", "--allowedTools", ",".join(ALLOWED_TOOLS),
                   "--add-dir", str(r.dir)]
            if settings.get("max_budget_usd"):
                cmd += ["--max-budget-usd", f"{float(settings['max_budget_usd']):g}"]
            if resume:
                cmd += ["--resume", resume]
            shown = f"작업 시작: {r.meta['request']['task']}"
            if followup is not None:
                shown = "\n".join(t for t in (SCALE_LABELS.get(scale_ref, "") if scale_ref else "",
                                              followup.strip()) if t)
            r.add_event({"k": "user", "text": shown})
            r.meta.update(status="running", model=model, auth=mode, started=_now(), cost_usd=None, turns=None)
            r.save()
            r.proc = subprocess.Popen(cmd, cwd=str(R2W), env=self.agent_env(settings), stdin=subprocess.DEVNULL,
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                                      errors="replace", start_new_session=True)
            r.stopping = False
            threading.Thread(target=self._pump, args=(r, r.proc), daemon=True).start()
        return r

    def _pump(self, r, proc):
        raw = open(r.dir / "stream.jsonl", "a", encoding="utf-8")
        try:
            for line in proc.stdout:
                raw.write(Key.redact(line))
                raw.flush()
                meta, events = parse_stream_line(line)
                with r.lock:
                    usage = meta.pop("_usage", None)
                    if usage:
                        r.meta["tokens_in"] = (r.meta.get("tokens_in") or 0) + int(usage.get("input_tokens") or 0) \
                            + int(usage.get("cache_read_input_tokens") or 0) + int(usage.get("cache_creation_input_tokens") or 0)
                        r.meta["tokens_out"] = (r.meta.get("tokens_out") or 0) + int(usage.get("output_tokens") or 0)
                    if meta.get("cost_usd") is not None:
                        r.meta["cost_total"] = round((r.meta.get("cost_total") or 0) + float(meta["cost_usd"]), 4)
                    r.meta.update({k: v for k, v in meta.items() if v is not None})
                    for e in events:
                        if e["k"] == "say":
                            r.last_say = e["text"]
                        elif e["k"] == "end":
                            if e["text"] == getattr(r, "last_say", None):  # the final reply was already shown
                                e["text"] = "실패로 끝났습니다." if e.get("err") else "에이전트가 작업을 마쳤습니다."
                            if e.get("err") and "selected model" in e["text"] + getattr(r, "last_say", ""):
                                r.add_event(e)
                                e = {"k": "sys", "err": True, "text": "이 계정에서 쓸 수 없는 모델입니다. 위쪽 모델을 "
                                     "'Claude Code 기본 모델'로 바꾸고 다시 실행하세요."}
                            elif e.get("err") and "Authentication" in e["text"] + getattr(r, "last_say", ""):
                                r.add_event(e)
                                e = {"k": "sys", "err": True, "text": "인증 실패: 위쪽 '확인' 버튼으로 키, 구독 토큰 또는 claude 로그인을 점검하세요."}
                        r.add_event(e)
        finally:
            raw.close()
            code = proc.wait()
            with r.lock:
                res = read_result(r.dir)
                r.meta["result_status"] = res.get("status")
                if getattr(r, "stopping", False):
                    r.meta["status"] = "stopped"
                elif code == 0 and not r.meta.get("final_error"):
                    r.meta["status"] = "done"
                else:
                    r.meta["status"] = "failed"
                    r.add_event({"k": "sys", "err": True, "text": f"에이전트가 종료 코드 {code}로 끝났습니다."})
                r.meta["finished"] = _now()
                r.save()

    def stop(self, rid):
        r = self.get(rid)
        p = r.proc
        if not r.running():
            return r
        r.stopping = True
        r.add_event({"k": "sys", "text": "중지 요청"})

        def kill():
            for sig, wait in ((signal.SIGINT, 5), (signal.SIGTERM, 5), (signal.SIGKILL, 0)):
                try:
                    os.killpg(p.pid, sig)
                except ProcessLookupError:
                    return
                t0 = time.time()
                while time.time() - t0 < wait:
                    if p.poll() is not None:
                        return
                    time.sleep(0.2)
        threading.Thread(target=kill, daemon=True).start()
        return r

    def delete(self, rid):
        r = self.get(rid)
        if r.running():
            raise ValueError("실행 중인 작업은 지울 수 없습니다. 먼저 중지하세요.")
        shutil.rmtree(r.dir)
        del self.runs[rid]


def read_result(d):
    try:
        return json.loads((Path(d) / "output/result.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}


# Scene-adapter capabilities that need Isaac Sim 5.1 (PhysX particle cloth: isaac_lab_scene_adapter.py refuses it on
# Lab 3; NuRec volumes: 6.2 renders Gaussian backgrounds as particle_field).
_ONLY_51 = {"deformable", "physx_particle_cloth", "rigid_deformable_contact", "nurec_volume"}


def write_scene_runner(run_dir, profile="5.1"):
    """Scene adapter configuration for the PhysX runner, from the upstream 5.1 example with real paths. Under the
    6.2 profile the same adapter runs through the upstream Lab 3 launcher (run_isaac_lab3.sh, profile 6.2, local
    runtime = envs/isaac62) and declares only what that runtime supports."""
    src = R2W / "real2sim/examples/scene-physx51-runner.json"
    name = "scene-physx62-runner.json" if profile == "6.2" else "scene-physx51-runner.json"
    dst = Path(run_dir) / "work" / name
    dst.parent.mkdir(parents=True, exist_ok=True)
    launcher = "run_isaac_lab3.sh" if profile == "6.2" else "run_isaac_sim51.sh"
    try:
        cfg = json.loads(src.read_text("utf-8"))
        cfg["argv"] = [str(R2W / "real2sim/scripts" / launcher) if a.endswith("/scripts/run_isaac_sim51.sh") else a
                       for a in cfg.get("argv", [])]
        if profile == "6.2":
            caps = [c for c in cfg.get("capabilities", []) if c not in _ONLY_51]
            cfg["capabilities"] = caps + [c for c in ("particle_field",) if c not in caps]
        _write_json(dst, cfg)
    except (OSError, ValueError):
        return str(src)
    return str(dst)


def new_upload_path(name):
    UPLOADS.mkdir(parents=True, exist_ok=True)
    base = Path(name).name
    if Path(base).suffix.lower() not in VIDEO_EXT | IMAGE_EXT:
        raise ValueError("영상(mp4, mov, mkv, webm, avi) 또는 사진(jpg, png) 파일만 올릴 수 있습니다.")
    return UPLOADS / f"{uuid.uuid4().hex[:8]}_{_slug(Path(base).stem)}{Path(base).suffix.lower()}"


# 크기 기준 (scale evidence) chosen in the form; real2sim twin.json scales: board / robot_visual / robot_joints / ...
# Printable boards: docs/charuco_board_<paper>.pdf from real2sim_gui/tools/make_charuco.py (same values).
BOARDS = {
    "board": ("A3", {"squares_x": 12, "squares_y": 9, "square_length": 0.03, "marker_length": 0.0225,
                     "dictionary": "DICT_5X5_100"}),
    "board_a4": ("A4", {"squares_x": 9, "squares_y": 6, "square_length": 0.03, "marker_length": 0.0225,
                        "dictionary": "DICT_5X5_100"}),
}


def _board_note(paper, b):
    return (f"a ChArUco board lies in the scene: {b['squares_x']} x {b['squares_y']} squares of 30 mm, 22.5 mm markers, "
            f"{b['dictionary']}, printed from docs/charuco_board_{paper}.pdf on {paper} at 100 %. Write "
            f"configs/<name>/charuco_board.json with exactly {json.dumps(b)} (`scale: board` needs the file, and its "
            "values must match the printed board) and use twin.json `scale: board` (recon.board). The robot is then "
            "placed in that metric scene; its visual fit is not the scale.")


SCALE_NOTES = {
    "auto": "not specified: decide from the video (a ChArUco board in view -> `board`; otherwise the robot).",
    **{k: _board_note(paper, b) for k, (paper, b) in BOARDS.items()},
    "robot": "the robot in the video: twin.json `scale: robot_visual` (or robot_joints with a joint readout).",
    "approx": "approximate, chosen explicitly by the person: twin.json `scale: robot_parts` (the robot's URDF part "
              "widths) or else `prior` (the depth models' own metric scale), the robot placed where its silhouettes "
              "stand in the posed frames. See the rules below.",
}
SCALE_LABELS = {"approx": "[크기 기준 변경] 찾은 로봇으로 계속: 크기는 URDF 베이스 폭 비교(안 되면 깊이 모델 추정), "
                          "로봇 위치는 영상 속 로봇 실루엣에서 추정",
                "robot": "[크기 기준 변경] 로봇 모델을 영상 속 로봇에 맞춤",
                "board": "[크기 기준 변경] ChArUco 보드 A3", "board_a4": "[크기 기준 변경] ChArUco 보드 A4",
                "auto": "[크기 기준 변경] 자동"}
# The person's explicit choice when no board was filmed and the robot fit cannot pass: upstream's documented `prior`
# scale (docs/scene/twin_pipeline.md: "the report marks the scale unverified") and its no-readout robot placement
# (pipeline/run_session.sh anchor stage -> scene.capture.robot_carve). No gate, threshold or frame selection changes.
APPROX_SCALE_NOTE = """\
- Approximate scale (the person chose it in the GUI, knowing the size is not fully verified): do not stop because the
  robot CAD fit cannot reach its gates, and do not ask for a re-shoot. Do NOT use `robot_visual` / `robot_joints`
  for the scale, and never apply, edit or hand-write a robot_visual anchor, a passing fit or an S1 record that claims
  a robot-calibrated metre. Use one of upstream's documented scales (docs/scene/twin_pipeline.md):
  1. `robot_parts` first, when the robot has part widths from its URDF (configs/robots/scale_refs/<robot>.json, written
     by the GUI; for RB-Y1 the wheeled base, 0.58 m wide with its wheels, from the official meshes): twin.json
     `"scale": "robot_parts", "scale_check": "prior"`, and configs/<name>/multiview.json `"robot": "<robot id>"` so
     recon.multiview reads that file. The part must be the TARGET robot's: the session photo (`--photo-at`) has to
     show the target robot's base facing the camera, unoccluded, and not the second RB-Y1 (choose the time so). Look
     at parsing/multiview/qa_multiview.jpg (the measured part). Width from one photo is foreshortening-sensitive: report it as
     URDF-referenced but unverified, with its ratio to `prior` from multiview.log ([scale] lines).
  2. `prior` (the depth models' own metric scale, "the report marks the scale unverified"), twin.json
     `"scale": "prior"`, when the target robot's base cannot be measured honestly (not in the photo, occluded, only the
     other robot found, no scale_refs file) or robot_parts fails. Say why in decisions.md.
- If this capture already has a session on the robot_visual route, keep it unchanged as the record of the abstained
  fit and make a derivative session for `prior` (new configs/<name>, same video and scene graph inputs, twin.json
  scale `robot_parts` or `prior`); reuse what the repository allows (the same video and its camera calibration), rerun from the stage
  that depends on the scale (`--from poses` at the latest) so every scale-dependent result is rebuilt.
- The robot: with `robot_parts` / `prior` and no joint readout, run_session.sh's anchor stage places it from its silhouettes in the
  posed frames (`apps/robot_cloud.py --state home`, robot masks, `scene.capture.robot_carve --apply`: the torso
  carved as a column, facing the support). Make sure the carved base is the TARGET robot (the one in front, at the
  task), not the second RB-Y1, a cart or a wheel: look at qa/splat/robot_carve.png and robot_carve_frames.jpg. If the
  wrong one wins, use robot masks that hold only the target robot (a new mask `--suffix` revision; the target-only
  labels made for the robot fit are fine) or a smaller `--reach` that leaves the other robot out, and say which.
- If the silhouette placement still does not land on the target robot (its overlay is off, the region is the wrong
  robot, or carving fails), do NOT apply it and do NOT stop: the observed robot pose is not required for the scene.
  Leave scene graph `photo_robot.base` unset (remove a wrong one you applied in this derivative session, keeping the
  log) and continue. The placements stage then gives the robot upstream's inferred standpoint at the task support
  (`scene.capture.presentation_robot`: "inferred presentation standpoint; no measured robot pose available", from the
  robot spec's standoff / lateral / yaw ranges; or `apps/placements.py` with `--robot-execution`), and export_usd puts
  the robot there (`real_base: false`). This is still "the robot we found": the same RB-Y1 + DG-5F model, standing at a
  working position in front of the support, not at its filmed spot.
- Review S1 honestly as what it is: scale `robot_parts` (URDF base width, one photo) or `prior`, not verified by a
  board or a passing CAD fit; robot base from silhouettes (a few cm) or not observed (inferred standpoint). An
  unobserved robot pose is a disclosed limitation, not a reason to block. The rest of the
  pipeline (S2-S6, objects, support, physics, delivery) keeps all its gates; finish through S6 and write scene.usdz.
- In summary.md (Korean), decisions.md and result.json notes state plainly which scale was used: 크기는 URDF 베이스
  폭 비교(robot_parts, 사진 한 장, 깊이 모델 대비 비율) 또는 깊이 모델 추정, 둘 다 보드만큼 검증되지 않음,
  로봇 위치는 영상 속 로봇 실루엣에서 추정(수 cm 오차 가능) 또는 실루엣 배치가 맞지 않아 작업대 앞 추정 작업 위치
  (촬영된 실제 위치 아님, 얼마나 어긋났었는지 함께), the earlier robot CAD fit abstained (its IoU and view
  count), and that a ChArUco board video would give a verified metre. A metric_scale claim is not made.
"""
ROBOT_SCALE_NOTE = """\
- Robot-based scale (robot_visual / robot_joints, docs/scene/visual_robot_support.md): the fit needs the target robot
  itself in at least 8 labelled views. If the room holds another robot of the same model, carts, or other things
  that the robot masks pick up, that is an identity/occlusion mistake of the labels: reject those frames through
  `observations.rejected_frames` with a reason read from the raw image (never chosen from CAD fit errors), and
  add independent occluder prompts (for example cart, cart wheel) through `observations.occluder_prompts`. Never lower
  a threshold. If fewer than 8 clean views of the target robot remain, or the fit abstains, do not stop: keep the
  abstained attempt as it is and finish the scene by the approximate-scale rules below (the fallback). In summary.md
  say, in Korean, that the scale is not verified and how to re-shoot for a verified one: the target robot whole and
  unoccluded from at least 8 different directions, the other robot out of frame or covered, or a ChArUco board
  (docs/charuco_board_A4.pdf or _A3.pdf, printed at 100 %) on the task surface with 크기 기준 = 보드 in the GUI.
"""




def scale_note(ref):
    """The prompt's scale evidence lines for the 크기 기준 choice."""
    ref = ref if ref in SCALE_NOTES else "auto"
    extra = ("" if ref in BOARDS else APPROX_SCALE_NOTE if ref == "approx" else
             ROBOT_SCALE_NOTE + "Approximate-scale fallback, only after the robot fit above cannot pass:\n"
             + APPROX_SCALE_NOTE)
    return SCALE_NOTES[ref] + ("\n" + extra.rstrip() if extra else "")


def texture_note():
    tex = R2W / "real2sim/assets/polyhaven/textures"
    n = sum(1 for d in tex.glob("*") if (d / "diff.jpg").is_file()) if tex.is_dir() else 0
    return f"{n} texture sets" if n else "NONE yet"


def keep_going_rule(run="<run folder>"):
    """Step 6 of prompt_template.md (keep going until a scene exists), for follow-ups of older conversations."""
    tpl = (HERE / "prompt_template.md").read_text("utf-8")
    m = re.search(r"^6\. .*?(?=^7\. )", tpl, re.S | re.M)
    return m.group(0).replace("{r2w}", str(R2W)).replace("{run}", str(run)).strip() if m else ""


def followup_text(text, scale_ref=None, run="<run folder>"):
    """A follow-up prompt; with a new 크기 기준 (scale_ref) its rules come first, as the person's own choice."""
    text = (text or "").strip()
    if scale_ref:
        head = (f"The person changed 크기 기준 (scale evidence) in the GUI for this same task: "
                f"{scale_note(scale_ref)}\nThis replaces the earlier scale rules of this conversation"
                + (" (including any stop for too few robot views)" if scale_ref == "approx" else "") + ". "
                "Continue from where the task stopped, using the existing work where the repository allows it.\n"
                "The person also changed how a stop is handled; step 6 of the task now reads:\n" + keep_going_rule(run))
        text = head + ("\n\nThe person also wrote:\n" + text if text else "")
    return ("The person added this instruction in the GUI (may be Korean). Continue the same task with it, "
            "and update the deliverables in the output folder:\n\n" + text)


ISAAC62 = ROOT / "envs/isaac62"
ISAAC62_PATCH = ROOT / "patches/real2worlds2real-isaac62.patch"
ENV_LOCAL = R2W / "real2sim/.env.local"
_ENV_BEGIN = "# >>> Real_to_sim GUI: Isaac Sim 6.2 (envs/isaac62) >>>"
_ENV_END = "# <<< Real_to_sim GUI <<<"


def isaac62_python():
    p = ISAAC62 / "bin/python"
    return str(p) if p.exists() and any(ISAAC62.glob("lib/python3*/site-packages/isaacsim/__init__.py")) else ""


def isaac_profile(settings):
    """5.1 (upstream default: docker / apptainer / local Isaac Lab 2.3) or 6.2 (this repository's envs/isaac62)."""
    p = settings.get("isaac_profile") or "auto"
    if p == "auto":
        return "6.2" if isaac62_python() else "5.1"
    return p


def isaac62_patched():
    """True when patches/real2worlds2real-isaac62.patch is applied to the submodule (setup_isaac62.sh does it)."""
    if not ISAAC62_PATCH.is_file():
        return False
    try:
        return subprocess.run(["git", "-C", str(R2W), "apply", "-R", "--check", str(ISAAC62_PATCH)],
                              capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def sync_env_local(profile):
    """Upstream tools/run_isaac.sh reads real2sim/.env.local after the environment, so its ISAAC_PYTHON wins. Under
    the 6.2 profile keep a marked block at its end that points at envs/isaac62; under 5.1 remove that block. Lines
    outside the block (the person's own or an agent's) are kept."""
    try:
        text = ENV_LOCAL.read_text("utf-8")
    except OSError:
        text = ""
    lines, skip = [], False
    for line in text.splitlines():
        if line.strip() == _ENV_BEGIN:
            skip = True
        elif line.strip() == _ENV_END:
            skip = False
        elif not skip:
            lines.append(line)
    while lines and not lines[-1].strip():
        lines.pop()
    if profile == "6.2":
        lines += ["", _ENV_BEGIN, "ISAAC_RUNTIME=host", f"ISAAC_PYTHON={ISAAC62 / 'bin/python'}", _ENV_END]
    new = "\n".join(lines) + "\n" if lines else ""
    if new != text and (new or ENV_LOCAL.exists()):
        ENV_LOCAL.parent.mkdir(parents=True, exist_ok=True)
        ENV_LOCAL.write_text(new, "utf-8")


def _isaac_version(py):
    """Isaac Sim version next to a python.sh (VERSION file) or of the pip `isaacsim` package of a python."""
    p = Path(py)
    for f in (p.parent / "VERSION", p.parent / "_isaac_sim/VERSION"):
        try:
            return f.read_text("utf-8").split("-")[0].strip()
        except OSError:
            pass
    for d in p.parent.parent.glob("lib/python3*/site-packages/isaacsim-*.dist-info"):
        return d.name[len("isaacsim-"):-len(".dist-info")]
    return "?"


def find_isaac_pythons(settings=None):
    """Isaac Sim installs that can open a scene: [(python, label)]. A python.sh of a standalone / Omniverse-launcher
    / Isaac Lab-linked Isaac Sim, or the python of a venv / conda env that has the pip `isaacsim` package."""
    settings = settings or {}
    home = Path.home()
    cands = [ISAAC62 / "bin/python"]   # this repository's Isaac Sim 6.2 (scripts/setup.sh --isaac62)
    for env in ("ISAACSIM_PATH", "ISAAC_PATH", "ISAACSIM_ROOT"):
        if os.environ.get(env):
            cands.append(Path(os.environ[env]) / "python.sh")
    if settings.get("isaaclab_root"):
        cands.append(Path(settings["isaaclab_root"]).expanduser() / "_isaac_sim/python.sh")
    pats = ["isaacsim/python.sh", "isaac-sim*/python.sh", "isaacsim*/python.sh", "isaac_sim*/python.sh",
            ".local/share/ov/pkg/isaac*sim*/python.sh", "IsaacLab/_isaac_sim/python.sh", "isaaclab/_isaac_sim/python.sh",
            "*/IsaacLab/_isaac_sim/python.sh", "Downloads/isaac*sim*/python.sh"]
    for pat in pats:
        cands += sorted(home.glob(pat), reverse=True)
    for root in ("/isaac-sim", "/opt/isaac-sim", "/opt/isaacsim", "/opt/nvidia/isaac-sim", "/workspace/isaaclab/_isaac_sim"):
        cands.append(Path(root) / "python.sh")
    cands += sorted(Path("/opt").glob("isaac*sim*/python.sh"), reverse=True)
    # pip installs (Isaac Sim 5.x: Python 3.11, 6.x: 3.12)
    envs = []
    for base in ("miniconda3/envs", "anaconda3/envs", "miniforge3/envs", "mambaforge/envs", ".conda/envs", "venvs",
                 ".virtualenvs", "envs"):
        envs += list((home / base).glob("*"))
    envs += [home / n for n in (".venv", "venv", "env_isaaclab", "IsaacLab/env_isaaclab", "isaaclab/env_isaaclab")]
    exe = shutil.which("isaacsim")
    if exe:
        envs.append(Path(exe).resolve().parent.parent)
    for e in envs:
        if any(e.glob("lib/python3*/site-packages/isaacsim/__init__.py")):
            cands.append(e / "bin/python")
    out, seen = [], set()
    for c in cands:
        try:
            if not (c.is_file() and os.access(c, os.X_OK)):
                continue
            if c.name == "python" and not any(c.parent.parent.glob("lib/python3*/site-packages/isaacsim/__init__.py")):
                continue
            key = str(c.parent.resolve() / c.name)   # venv pythons are symlinks to one shared interpreter
        except OSError:
            continue
        if key in seen:
            continue
        seen.add(key)
        kind = "pip" if c.name == "python" else "python.sh"
        if c == ISAAC62 / "bin/python":
            kind = "이 프로젝트 전용 envs/isaac62"
        out.append((str(c), f"Isaac Sim {_isaac_version(c)} ({kind}) {c.parent}"))
    want = "Isaac Sim " + isaac_profile(settings)   # the selected version first (5.1's renderer may not start here)
    out.sort(key=lambda x: (not x[1].startswith(want), not x[1].startswith("Isaac Sim 5")))
    return out


def isaac_python(settings):
    """The configured Isaac Sim python, or the first one found on this PC."""
    py = (settings.get("isaac_python") or "").strip()
    if py:
        return str(Path(py).expanduser())
    found = find_isaac_pythons(settings)
    return found[0][0] if found else ""


def isaac_view_mode(settings, env=None):
    """'window' (Isaac Sim's own window on this machine's display) or 'stream' (no window here; WebRTC to the
    PC the person sits at). Auto picks stream when the GUI was started from an SSH login (MobaXterm etc.), where a
    window would land on the server's monitor or fail on a forwarded X display, or when there is no display at all."""
    env = os.environ if env is None else env
    mode = settings.get("isaac_view") or "auto"
    if mode in ("window", "stream"):
        return mode
    return "stream" if env.get("SSH_CONNECTION") or not (env.get("DISPLAY") or env.get("WAYLAND_DISPLAY")) else "window"


def stream_address(env=None):
    """The server address a WebRTC client should connect to: the one the SSH login reached, else the default route."""
    env = os.environ if env is None else env
    parts = env.get("SSH_CONNECTION", "").split()
    if len(parts) >= 3 and parts[2] not in ("127.0.0.1", "::1"):
        return parts[2]
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("10.255.255.255", 1))   # sends nothing; picks the outgoing interface
            return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"


def port_in_use(port):
    with socket.socket() as sock:
        sock.settimeout(0.3)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def isaac_open_command(settings, usd=None, env=None):
    py = isaac_python(settings)
    script = str(HERE / "tools/open_in_isaac.py")
    if not py:
        return None
    cmd = [py, script] + (["--usd", str(usd)] if usd else [])
    if isaac_view_mode(settings, env) == "stream":
        cmd += ["--stream", "--public-ip", stream_address(env)]
    return cmd
