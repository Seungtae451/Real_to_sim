#!/usr/bin/env python3
"""Real to Sim GUI: film a real place, get an Isaac Sim scene.

Put in a video (or photos) of the environment where the robot should go, enter a Claude API key, and the GUI runs a
headless Claude Code agent on the Real2Worlds2Real pipeline (UC Berkeley / UIUC / CMU / NVIDIA, MIT license,
github.com/real2worlds2real/real2worlds2real). The agent reconstructs the scene and delivers a USD(Z) that opens in
Isaac Sim 5.1. The page shows the agent's progress live and the results (USD, previews, summary).

Run:   bash scripts/run_gui.sh            -> http://127.0.0.1:7880/
Server binds 127.0.0.1 only. The only network traffic is the agent's own (Anthropic API, and whatever the pipeline
downloads), plus the optional key check (GET api.anthropic.com/v1/models).
"""
import argparse
import json
import mimetypes
import os
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import agent  # noqa: E402
import checks  # noqa: E402

LOCK = threading.RLock()
APP = {"mgr": None, "settings": None, "checks": [], "checks_busy": False, "allowed": set(), "viewers": []}
MAX_UPLOAD = 20 * 1024 ** 3


def refresh_checks():
    with LOCK:
        if APP["checks_busy"]:
            return
        APP["checks_busy"] = True

    def work():
        try:
            res = checks.run_checks(APP["settings"])
        except Exception as exc:  # noqa: BLE001
            res = [checks.item("err", "점검 오류", False, f"{type(exc).__name__}: {exc}")]
        with LOCK:
            APP["checks"], APP["checks_busy"] = res, False
    threading.Thread(target=work, daemon=True).start()


def state():
    return {"settings": APP["settings"], "models": agent.MODELS, "robots": agent.robot_choices(), "goals": agent.GOALS,
            "routes": agent.ROUTES, "key": {"set": bool(agent.Key.value), "masked": agent.Key.masked(),
                                            "remembered": agent.KEY_FILE.is_file()},
            "auth": agent.auth_state(APP["settings"]),
            "runs": APP["mgr"].list(), "checks": APP["checks"], "checks_busy": APP["checks_busy"],
            "root": str(agent.ROOT)}


def file_info(p):
    p = Path(p)
    return {"path": str(p), "name": p.name, "size": p.stat().st_size, "kind": agent.kind_of(p)}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def send(self, body, ctype, status=200, extra=None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def reply(self, data, status=200):
        if status == 403:
            self.close_connection = True  # an unread request body must not be parsed as the next request
        self.send(json.dumps(data, ensure_ascii=False).encode(), "application/json; charset=utf-8", status)

    def host_ok(self):
        # Blocks DNS rebinding: only requests addressed to loopback are served.
        return self.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost")

    def send_file(self, path):
        """Serve a file with Range support (videos seek in the browser)."""
        size = path.stat().st_size
        ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if path.suffix.lower() in (".md", ".txt", ".json", ".log", ".usda"):
            ctype = "text/plain; charset=utf-8"
        start, end, status = 0, size - 1, 200
        rng = self.headers.get("Range", "")
        if rng.startswith("bytes="):
            a, _, b = rng[6:].split(",")[0].partition("-")
            if a:
                start, end = int(a), (int(b) if b else size - 1)
            elif b:
                start = max(0, size - int(b))
            end = min(end, size - 1)
            if start > end:
                return self.send(b"", ctype, 416, {"Content-Range": f"bytes */{size}"})
            status = 206
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if status == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        with open(path, "rb") as f:
            f.seek(start)
            left = end - start + 1
            while left > 0:
                chunk = f.read(min(1 << 20, left))
                if not chunk:
                    break
                self.wfile.write(chunk)
                left -= len(chunk)

    def do_GET(self):
        if not self.host_ok():
            return self.reply({"error": "Forbidden"}, 403)
        url = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if url.path == "/":
                self.send((HERE / "page.html").read_bytes(), "text/html; charset=utf-8")
            elif url.path == "/api/state":
                self.reply(state())
            elif url.path == "/api/run":
                r = APP["mgr"].get(q["id"])
                with r.lock:
                    self.reply(r.state(int(q.get("since", 0))))
            elif url.path == "/api/media":
                if "run" in q:
                    r = APP["mgr"].get(q["run"])
                    p = agent.safe_child(r.dir, q["rel"])
                else:
                    p = Path(q["path"]).resolve()
                    if str(p) not in APP["allowed"]:
                        raise ValueError("허용되지 않은 파일")
                if not p.is_file():
                    return self.reply({"error": "Not found"}, 404)
                self.send_file(p)
            else:
                self.reply({"error": "Not found"}, 404)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception as exc:  # noqa: BLE001 - shown in the page
            self.reply({"error": f"{type(exc).__name__}: {exc}"}, 400)

    def do_POST(self):
        if not self.host_ok():
            return self.reply({"error": "Forbidden"}, 403)
        path = urlparse(self.path).path
        ctype = self.headers.get("Content-Type", "").split(";")[0]
        try:
            if path == "/api/upload":
                # Raw bytes. The custom header forces a CORS preflight, so other web pages cannot post here.
                if ctype != "application/octet-stream" or self.headers.get("X-Real2Sim") != "1":
                    return self.reply({"error": "Forbidden"}, 403)
                return self.reply(self.upload())
            if ctype != "application/json":
                return self.reply({"error": "Forbidden"}, 403)
            req = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            mgr, s = APP["mgr"], APP["settings"]
            if path == "/api/key":
                agent.Key.set(req.get("key", ""), bool(req.get("remember")))
                refresh_checks()
                return self.reply(state())
            if path == "/api/key/verify":
                ok, msg, ids = agent.verify_key(req.get("key") or None, s)
                return self.reply({"ok": ok, "message": msg, "models": ids})
            if path == "/api/settings":
                with LOCK:
                    APP["settings"] = agent.save_settings(req.get("settings", {}))
                refresh_checks()
                return self.reply(state())
            if path == "/api/checks":
                refresh_checks()
                return self.reply(state())
            if path == "/api/addpath":
                p = Path(str(req.get("path", "")).strip()).expanduser().resolve()
                if not p.is_file():
                    raise ValueError(f"파일이 없습니다: {p}")
                if p.suffix.lower() not in agent.VIDEO_EXT | agent.IMAGE_EXT:
                    raise ValueError("영상 또는 사진 파일이 아닙니다.")
                APP["allowed"].add(str(p))
                return self.reply(file_info(p))
            if path == "/api/create":
                r = mgr.create(req, s)
                if req.get("start"):
                    mgr.start(r.id, s)
                return self.reply({"id": r.id, "runs": mgr.list()})
            if path == "/api/start":
                mgr.start(req["id"], s)
                return self.reply({"ok": True, "runs": mgr.list()})
            if path == "/api/followup":
                text = (req.get("text") or "").strip()
                scale_ref = req.get("scale_ref") or None
                if not text and not scale_ref:
                    raise ValueError("추가 지시를 적어 주세요.")
                mgr.start(req["id"], s, followup=text, scale_ref=scale_ref)
                return self.reply({"ok": True, "runs": mgr.list()})
            if path == "/api/stop":
                mgr.stop(req["id"])
                return self.reply({"ok": True})
            if path == "/api/delete":
                mgr.delete(req["id"])
                return self.reply({"runs": mgr.list()})
            if path == "/api/isaac/find":
                return self.reply({"found": agent.find_isaac_pythons(s), "current": agent.isaac_python(s)})
            if path == "/api/open_isaac":
                if req.get("id"):
                    r = mgr.get(req["id"])
                    usd = agent.safe_child(r.dir, req["rel"])
                    logpath = r.dir / "work/isaac_viewer.log"
                else:   # just start Isaac Sim (settings button)
                    usd, logpath = None, agent.RUNS / "isaac_viewer.log"
                cmd = agent.isaac_open_command(s, usd)
                if not cmd:
                    raise ValueError("이 PC에서 Isaac Sim을 찾지 못했습니다. 설정의 '결과 보기용 Isaac Sim'에 "
                                     "python.sh 경로를 넣어 주세요.")
                stream = "--stream" in cmd
                if stream and agent.port_in_use(49100):
                    raise ValueError("이미 스트리밍 중인 Isaac Sim이 있습니다 (포트 49100). 스트림 화면에서 File > Exit로 "
                                     "끄고 다시 누르세요. 한 번에 하나만 볼 수 있습니다.")
                logpath.parent.mkdir(parents=True, exist_ok=True)
                log = open(logpath, "a")
                env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME")}
                env.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")   # a pip Isaac Sim would wait for a typed EULA answer
                APP["viewers"].append(subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env,
                                                       start_new_session=True))
                msg = ""
                if stream:
                    ip = cmd[cmd.index("--public-ip") + 1]
                    msg = (f"원격 보기(스트리밍)로 켭니다. 내 PC의 'Isaac Sim WebRTC Streaming Client'에서 {ip} 로 "
                           f"Connect 하세요 (1~2분 뒤, 처음엔 더 걸림). 기록: {logpath}")
                return self.reply({"ok": True, "command": " ".join(cmd), "stream": stream, "message": msg})
            self.reply({"error": "Not found"}, 404)
        except Exception as exc:  # noqa: BLE001 - shown in the page
            self.reply({"error": f"{type(exc).__name__}: {exc}"}, 400)

    def upload(self):
        name = parse_qs(urlparse(self.path).query).get("name", ["video.mp4"])[0]
        length = int(self.headers.get("Content-Length", 0))
        if length <= 0 or length > MAX_UPLOAD:
            raise ValueError("파일 크기")
        dst = agent.new_upload_path(name)
        tmp = dst.with_suffix(dst.suffix + ".part")
        left = length
        with open(tmp, "wb") as f:
            while left > 0:
                chunk = self.rfile.read(min(1 << 20, left))
                if not chunk:
                    break
                f.write(chunk)
                left -= len(chunk)
        if left:
            tmp.unlink(missing_ok=True)
            raise ValueError("업로드가 중간에 끊겼습니다.")
        tmp.replace(dst)
        APP["allowed"].add(str(dst.resolve()))
        return file_info(dst.resolve())


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=7880)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--selftest", action="store_true", help="run the built-in test with a fake agent, then exit")
    args = parser.parse_args()
    if args.selftest:
        import selftest
        return selftest.run()
    agent.Key.load()
    APP["settings"] = agent.load_settings()
    APP["mgr"] = agent.Manager()
    refresh_checks()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"Real to Sim GUI: {url}  (loopback only)")
    if not args.no_browser:
        threading.Timer(0.5, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return None


if __name__ == "__main__":
    sys.exit(main())
