"""End-to-end test of the GUI with a fake `claude` agent (no API key, no GPU, no network). `setup.sh` runs it.

Covers: upload / path add, run creation, the agent command line, stream-json parsing, API-key redaction, outputs,
follow-up with --resume, subscription token and claude-login auth, the Isaac Sim 5.1 / 6.2 profiles, stop, Range
requests and the request guards.
"""
import http.client
import json
import os
import shutil
import stat
import sys
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer
from pathlib import Path

import agent
import real2sim_gui as gui

FAKE_KEY = "sk-ant-test-0123456789abcdefghijklmnop"
FAKE_TOKEN = "sk-ant-oat01-0123456789abcdefghijklmnop"
FAKE_CLAUDE = r'''#!/usr/bin/env python3
import json, os, sys, time
args = sys.argv[1:]
if "--version" in args:
    print("9.9.9 (Claude Code, fake)")
    sys.exit(0)
if args[:2] == ["auth", "status"]:
    print(json.dumps({"loggedIn": os.environ.get("FAKE_LOGGED_IN") == "1", "authMethod": "claude.ai"}))
    sys.exit(0)
with open(os.environ["FAKE_ARGS_LOG"], "a") as f:
    f.write(json.dumps(args) + "\n")
with open(os.environ["FAKE_ARGS_LOG"] + ".env", "a") as f:
    f.write(json.dumps({k: k in os.environ for k in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN")}) + "\n")
prompt = args[args.index("-p") + 1]
run = args[args.index("--add-dir") + 1]
sid = "sess-resumed" if "--resume" in args else "sess-1"
def out(o):
    print(json.dumps(o), flush=True)
out({"type": "system", "subtype": "init", "session_id": sid, "model": args[args.index("--model") + 1] if "--model" in args else "default", "tools": ["Bash", "Read"]})
print("stderr-like line with key " + os.environ.get("ANTHROPIC_API_KEY", "")
      + os.environ.get("CLAUDE_CODE_OAUTH_TOKEN", ""), flush=True)
out({"type": "assistant", "session_id": sid, "message": {"usage": {"input_tokens": 100, "output_tokens": 20},
     "content": [{"type": "text", "text": "영상을 확인합니다."},
                 {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "ls " + run}}]}})
out({"type": "user", "session_id": sid, "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": "input\noutput", "is_error": False}]}})
if "SLOW" in prompt:
    time.sleep(60)
o = os.path.join(run, "output")
os.makedirs(os.path.join(o, "previews"), exist_ok=True)
open(os.path.join(o, "scene.usda"), "w").write("#usda 1.0\n")
open(os.path.join(o, "previews", "view.png"), "wb").write(b"\x89PNG\r\n\x1a\n")
open(os.path.join(o, "summary.md"), "w").write("# 요약\n테스트 장면\n")
json.dump({"status": "done", "scene": "scene.usda", "route": "quick", "notes": "fake"}, open(os.path.join(o, "result.json"), "w"))
out({"type": "result", "subtype": "success", "is_error": False, "result": "완료", "session_id": sid,
     "total_cost_usd": 0.12, "num_turns": 3})
'''


def check(cond, what):
    if not cond:
        raise AssertionError(what)
    print("  ok ", what)


def req(port, method, path, body=None, headers=None, raw=False):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    h = {"Host": f"127.0.0.1:{port}"}
    if body is not None and not raw:
        body = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    h.update(headers or {})
    c.request(method, path, body=body, headers=h)
    r = c.getresponse()
    data = r.read()
    c.close()
    return r.status, data, dict(r.getheaders())


def wait_status(port, rid, want, timeout=30):
    t0 = time.time()
    while time.time() - t0 < timeout:
        _, d, _ = req(port, "GET", f"/api/run?id={rid}")
        st = json.loads(d)
        if st["run"]["status"] == want and not st["run"]["running"]:
            return st
        time.sleep(0.2)
    raise AssertionError(f"run did not reach {want}: {st['run']['status']}")


def run():
    tmp = Path(tempfile.mkdtemp(prefix="real2sim_gui_test_"))
    try:
        # isolate every path the app writes
        agent.RUNS, agent.UPLOADS = tmp / "runs", tmp / "runs/_uploads"
        agent.SETTINGS_FILE, agent.KEY_FILE = tmp / "settings.json", tmp / "cfg/anthropic_key"
        agent.ISAAC62, agent.ENV_LOCAL = tmp / "envs/isaac62", tmp / "real2sim/.env.local"   # not this PC's
        fake = tmp / "bin/claude"
        fake.parent.mkdir()
        fake.write_text(FAKE_CLAUDE.replace("#!/usr/bin/env python3", "#!" + sys.executable))
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        os.environ["FAKE_ARGS_LOG"] = str(tmp / "args.jsonl")
        for k in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "FAKE_LOGGED_IN"):
            os.environ.pop(k, None)
        agent.save_settings({"claude": str(fake)})
        gui.APP.update(settings=agent.load_settings(), mgr=agent.Manager())
        gui.APP["checks"] = []
        r2w_ok = (agent.R2W / "AGENTS.md").exists()
        server = ThreadingHTTPServer(("127.0.0.1", 0), gui.Handler)
        port = server.server_address[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        print("server", port)

        # guards
        s, _, _ = req(port, "GET", "/api/state", headers={"Host": "evil.example:80"})
        check(s == 403, "foreign Host header refused")
        s, _, _ = req(port, "POST", "/api/upload?name=a.mp4", b"x" * 10, {"Content-Type": "application/octet-stream"}, raw=True)
        check(s == 403, "upload without X-Real2Sim header refused")
        s, d, _ = req(port, "POST", "/api/key", {"key": "bad key!"})
        check(s == 400, "malformed API key rejected")

        # key
        s, d, _ = req(port, "POST", "/api/key", {"key": FAKE_KEY, "remember": True})
        st = json.loads(d)
        check(s == 200 and st["key"]["set"] and FAKE_KEY not in d.decode(), "API key set, never echoed back")
        check(oct(agent.KEY_FILE.stat().st_mode & 0o777) == "0o600", "remembered key file is mode 600")

        # upload + path
        video = bytes(range(256)) * 4000
        s, d, _ = req(port, "POST", "/api/upload?name=room%20scan.mp4", video,
                      {"Content-Type": "application/octet-stream", "X-Real2Sim": "1"}, raw=True)
        up = json.loads(d)
        check(s == 200 and Path(up["path"]).stat().st_size == len(video), "video upload stored")
        s, d, h = req(port, "GET", "/api/media?path=" + up["path"], headers={"Range": "bytes=10-19"})
        check(s == 206 and d == video[10:20] and h["Content-Range"] == f"bytes 10-19/{len(video)}", "Range request")
        s, _, _ = req(port, "GET", "/api/media?path=/etc/passwd")
        check(s == 400, "arbitrary file not served")
        photo = tmp / "desk.jpg"
        photo.write_bytes(b"\xff\xd8\xff")
        s, d, _ = req(port, "POST", "/api/addpath", {"path": str(photo)})
        check(s == 200 and json.loads(d)["kind"] == "image", "local path added")

        if not r2w_ok:
            print("  skip agent run tests: real2worlds2real submodule not checked out")
            return 0
        # create + run
        s, d, _ = req(port, "POST", "/api/create", {"videos": [up["path"], str(photo)], "task": "책상 위 컵 옮기기",
                                                    "name": "desk test", "robot": "franka_panda", "goal": "scene",
                                                    "route": "quick", "start": True})
        check(s == 200, f"run created and started {d[:200]!r}")
        rid = json.loads(d)["id"]
        st = wait_status(port, rid, "done")
        rd = agent.RUNS / rid
        check(not Path(up["path"]).exists() and any((rd / "input").glob("*.mp4")), "upload moved into the run")
        check(photo.exists(), "local original kept")
        args = json.loads((tmp / "args.jsonl").read_text().splitlines()[0])
        print("   agent argv:", [a if len(a) < 80 else a[:60] + "…" for a in args])
        check("--model" not in args and "--add-dir" in args
              and "--permission-mode" in args and "--bare" in args and args[args.index("--max-budget-usd") + 1] == "30"
              and "--resume" not in args, "agent command line")
        prompt = args[args.index("-p") + 1]
        check("책상 위 컵 옮기기" in prompt and str(rd / "output") in prompt and "Franka Panda" in prompt, "prompt filled")
        kinds = [e["k"] for e in st["events"]]
        check(kinds[:2] == ["user", "sys"] and "say" in kinds and "tool" in kinds and "result" in kinds
              and kinds[-1] == "end", f"events parsed {kinds}")
        everything = (rd / "stream.jsonl").read_text() + (rd / "events.jsonl").read_text() + (rd / "run.json").read_text()
        check(FAKE_KEY not in everything and "[API_KEY]" in everything, "API key redacted in logs")
        check(st["run"]["session_id"] == "sess-1" and st["run"]["cost_usd"] == 0.12 and st["run"]["tokens_in"] == 100,
              "session, cost, tokens recorded")
        out = st["outputs"]
        check(any(f["kind"] == "usd" for f in out["files"]) and "summary.md" in out["texts"]
              and st["run"]["result_status"] == "done", "outputs listed")
        runner = json.loads((rd / "work/scene-physx51-runner.json").read_text())
        check(runner["argv"][0] == str(agent.R2W / "real2sim/scripts/run_isaac_sim51.sh"), "scene runner path rewritten")
        s, d, _ = req(port, "GET", f"/api/media?run={rid}&rel=output/summary.md")
        check(s == 200 and "테스트 장면" in d.decode(), "run file served")
        s, _, _ = req(port, "GET", f"/api/media?run={rid}&rel=../../settings.json")
        check(s == 400, "path traversal refused")

        # robots added to the repository (robots/<id>/robot.json)
        ids = [k for k, _ in agent.robot_choices()]
        check("rby1" in ids and "rby1_dg5f" in ids and ids.index("rby1_dg5f") < ids.index("none"), "custom robots listed")
        s, d, _ = req(port, "POST", "/api/create", {"videos": [str(photo)], "task": "RB-Y1 test", "robot": "rby1_dg5f",
                                                    "route": "metric", "start": True})
        rid3 = json.loads(d)["id"]
        wait_status(port, rid3, "done")
        args = json.loads((tmp / "args.jsonl").read_text().splitlines()[-1])
        p3 = args[args.index("-p") + 1]
        spec = json.loads((agent.R2W / "real2sim/configs/robots/rby1_dg5f.json").read_text())
        check(str(agent.ROOT / "robots/rby1_dg5f/rby1_dg5f.urdf") in p3 and "--robots rby1_dg5f" in p3
              and spec["urdf"]["body"] == str(agent.ROOT / "robots/rby1_dg5f/rby1_dg5f.urdf")
              and spec["arms"]["right"]["tcp_link"] == "rl_dg_palm", "custom robot URDF + spec handed to the agent")
        refs = json.loads((agent.R2W / "real2sim/configs/robots/scale_refs/rby1_dg5f.json").read_text())
        check(refs["parts"][0]["width"] == 0.58 and "front_to_origin" in refs["parts"][0],
              "RB-Y1 URDF base width installed for scale robot_parts")
        req(port, "POST", "/api/delete", {"id": rid3})

        # follow-up resumes the session
        s, d, _ = req(port, "POST", "/api/followup", {"id": rid, "text": "컵을 더 크게"})
        check(s == 200, "follow-up started")
        st = wait_status(port, rid, "done")
        args = json.loads((tmp / "args.jsonl").read_text().splitlines()[-1])
        check(args[args.index("--resume") + 1] == "sess-1" and "컵을 더 크게" in args[args.index("-p") + 1], "follow-up uses --resume")
        check(st["run"]["cost_total"] == 0.24, "cost accumulates over turns")

        # 찾은 로봇으로 계속: the follow-up switches 크기 기준 to approx (upstream `prior` + silhouette placement)
        s, d, _ = req(port, "POST", "/api/followup", {"id": rid, "text": "", "scale_ref": "approx"})
        check(s == 200, "approx follow-up started without text")
        st = wait_status(port, rid, "done")
        args = json.loads((tmp / "args.jsonl").read_text().splitlines()[-1])
        pa = args[args.index("-p") + 1]
        check(args[args.index("--resume") + 1] == "sess-resumed" and '"scale": "prior"' in pa and "robot_carve" in pa
              and "never apply, edit" in pa and "8 labelled views" not in pa and "Keep going until a scene exists" in pa
              and json.loads((agent.RUNS / rid / "run.json").read_text())["request"]["scale_ref"] == "approx",
              "approx follow-up: prior scale + carved robot, request updated")
        s, d, _ = req(port, "POST", "/api/followup", {"id": rid, "text": "", "scale_ref": "metre"})
        check(s != 200, "unknown 크기 기준 refused")
        s, d, _ = req(port, "POST", "/api/followup", {"id": rid, "text": ""})
        check(s != 200, "empty follow-up refused")
        gui.APP["mgr"].get(rid).meta["request"]["scale_ref"] = "auto"

        # subscription token (claude setup-token): no --bare, CLAUDE_CODE_OAUTH_TOKEN instead of ANTHROPIC_API_KEY
        def last_run():
            lines = (tmp / "args.jsonl").read_text().splitlines()
            return json.loads(lines[-1]), json.loads((tmp / "args.jsonl.env").read_text().splitlines()[-1])
        s, d, _ = req(port, "POST", "/api/settings", {"settings": {"model": "opus"}})
        check(s == 200 and json.loads(d)["settings"]["model"] == "opus", "model alias saved")
        s, d, _ = req(port, "POST", "/api/key", {"key": FAKE_TOKEN})
        st = json.loads(d)
        check(s == 200 and st["auth"]["mode"] == "token" and FAKE_TOKEN not in d.decode(), "subscription token set")
        s, d, _ = req(port, "POST", "/api/create", {"videos": [str(photo)], "task": "token run", "start": True})
        rid4 = json.loads(d)["id"]
        wait_status(port, rid4, "done")
        args, env = last_run()
        check(args[args.index("--model") + 1] == "opus", "model alias passed as --model")
        check("--bare" not in args and args[args.index("--setting-sources") + 1] == "project,local"
              and "--strict-mcp-config" in args and env == {"ANTHROPIC_API_KEY": False, "CLAUDE_CODE_OAUTH_TOKEN": True},
              "token run: no --bare, token passed as CLAUDE_CODE_OAUTH_TOKEN")
        logs = (agent.RUNS / rid4 / "stream.jsonl").read_text()
        check(FAKE_TOKEN not in logs and "[API_KEY]" in logs, "token redacted in logs")
        req(port, "POST", "/api/delete", {"id": rid4})

        # no key: the claude login on this PC
        os.environ["ANTHROPIC_API_KEY"] = "sk-ant-shell-key-should-not-leak-000"
        s, d, _ = req(port, "POST", "/api/key", {"key": ""})
        st = json.loads(d)
        check(st["auth"]["mode"] == "login" and not st["auth"]["ready"], "no key and not logged in")
        s, d, _ = req(port, "POST", "/api/create", {"videos": [str(photo)], "task": "login run", "start": True})
        check(s == 400 and "claude auth login" in json.loads(d)["error"], "run refused without any credentials")
        os.environ["FAKE_LOGGED_IN"] = "1"
        agent._login_cache["v"] = None
        s, d, _ = req(port, "POST", "/api/create", {"videos": [str(photo)], "task": "login run", "start": True})
        check(s == 200, "run allowed with claude login")
        rid5 = json.loads(d)["id"]
        wait_status(port, rid5, "done")
        args, env = last_run()
        check("--bare" not in args and "--setting-sources" not in args
              and env == {"ANTHROPIC_API_KEY": False, "CLAUDE_CODE_OAUTH_TOKEN": False},
              "login run: no key in the environment")
        os.environ.pop("ANTHROPIC_API_KEY")
        req(port, "POST", "/api/delete", {"id": rid5})

        # a model name from an older version falls back to the Claude Code default
        agent.SETTINGS_FILE.write_text(json.dumps({**agent.load_settings(), "model": "claude-old-1"}))
        check(agent.load_settings()["model"] == "default", "unknown saved model falls back to default")

        # Isaac Sim viewer: found on this PC without settings, opens a result
        fake_home = tmp / "home"
        isaac = fake_home / "isaacsim"
        isaac.mkdir(parents=True)
        (isaac / "VERSION").write_text("5.1.0-rc.19+release")
        (isaac / "python.sh").write_text("#!/bin/sh\necho \"$@\" > " + str(tmp / "isaac_args.txt") + "\n")
        (isaac / "python.sh").chmod(0o755)
        old_home = os.environ.get("HOME")
        os.environ["HOME"] = str(fake_home)
        try:
            s, d, _ = req(port, "POST", "/api/isaac/find", {})
            j = json.loads(d)
            check(s == 200 and j["found"] and j["found"][0][0] == str(isaac / "python.sh")
                  and "Isaac Sim 5.1.0" in j["found"][0][1] and j["current"] == str(isaac / "python.sh"),
                  "Isaac Sim found in a common location")
            s, d, _ = req(port, "POST", "/api/open_isaac", {"id": rid, "rel": "output/scene.usda"})
            time.sleep(0.5)
            got = (tmp / "isaac_args.txt").read_text()
            check(s == 200 and "open_in_isaac.py" in got and str(rd / "output/scene.usda") in got, "result opened in Isaac Sim")
            s, d, _ = req(port, "POST", "/api/open_isaac", {})
            time.sleep(0.5)
            check(s == 200 and "--usd" not in (tmp / "isaac_args.txt").read_text(), "Isaac Sim started without a scene")
        finally:
            os.environ["HOME"] = old_home or ""

        # Isaac Sim 6.2 in the project's own envs/isaac62: auto profile, agent environment, prompt, scene runner,
        # .env.local block, viewer order
        check(agent.isaac_profile(agent.load_settings()) == "5.1", "auto profile is 5.1 without envs/isaac62")
        site = agent.ISAAC62 / "lib/python3.12/site-packages"
        (site / "isaacsim").mkdir(parents=True)
        (site / "isaacsim/__init__.py").write_text("")
        (site / "isaacsim-6.2.0.0.dist-info").mkdir()
        (agent.ISAAC62 / "bin").mkdir()
        (agent.ISAAC62 / "bin/python").write_text("#!/bin/sh\n")
        (agent.ISAAC62 / "bin/python").chmod(0o755)
        st = agent.load_settings()
        check(agent.isaac_profile(st) == "6.2", "auto profile is 6.2 with envs/isaac62")
        env = gui.APP["mgr"].agent_env(st)
        check(env["REAL2SIM_ISAAC_PROFILE"] == "6.2" and env["REAL2SIM_SIM_RUNTIME"] == "local"
              and env["REAL2SIM_ISAACLAB_ROOT"] == str(agent.ISAAC62 / "isaaclab")
              and env["ISAAC_PYTHON"] == str(agent.ISAAC62 / "bin/python") and env["ISAAC_RUNTIME"] == "host",
              "6.2 agent environment points both launchers at envs/isaac62")
        prompt = gui.APP["mgr"].build_prompt(gui.APP["mgr"].get(rid), st)
        runner = json.loads(next((agent.RUNS / rid / "work").glob("scene-physx62-runner.json")).read_text())
        check("REAL2SIM_ISAAC_PROFILE=6.2" in prompt and "isaac-sim-migration" in prompt and "5.1 profile" not in prompt
              and runner["argv"][0].endswith("/real2sim/scripts/run_isaac_lab3.sh")
              and "physx_particle_cloth" not in runner["capabilities"] and "particle_field" in runner["capabilities"],
              "6.2 prompt and scene runner")
        check("Approximate-scale fallback" in prompt and "do not stop" in prompt, "prompt: robot fit falls back to approx")
        check("rejected_frames" in prompt and "charuco_board_A4.pdf" in prompt and "{" not in prompt.split("## Inputs")[1][:2000],
              "prompt: scale evidence note (auto) with the robot-identity rules")
        r0 = gui.APP["mgr"].get(rid)
        r0.meta["request"]["scale_ref"] = "board"
        pb = gui.APP["mgr"].build_prompt(r0, st)
        check("scale: board" in pb and "rejected_frames" not in pb, "prompt: board scale evidence")
        r0.meta["request"]["scale_ref"] = "board_a4"
        pb = gui.APP["mgr"].build_prompt(r0, st)
        check('"squares_x": 9, "squares_y": 6' in pb and "charuco_board_A4.pdf" in pb and "rejected_frames" not in pb,
              "prompt: A4 board (9 x 6 x 30 mm) scale evidence")
        r0.meta["request"]["scale_ref"] = "approx"
        r0.meta["request"]["metric_scale"] = True
        pb = gui.APP["mgr"].build_prompt(r0, st)
        check("Keep going until a scene exists" in pb and "Approximate-scale fallback" not in pb, "prompt: keep going to a scene; approx has no fallback header")
        check('"scale": "prior"' in pb and '"scale": "robot_parts"' in pb and "robot_carve" in pb
              and "presentation_robot" in pb and "at least 8 labelled views" not in pb
              and "metric_scale" not in pb.split("Claims that must have positive evidence:")[1].splitlines()[0],
              "prompt: approx scale (prior, robot from silhouettes, no metric claim)")
        r0.meta["request"]["metric_scale"] = False
        r0.meta["request"]["scale_ref"] = "auto"
        agent.ENV_LOCAL.parent.mkdir(parents=True)
        agent.ENV_LOCAL.write_text("SCENE_RECONSTRUCTION_X=1\nISAAC_PYTHON=/old/isaac51/python.sh\n")
        agent.sync_env_local("6.2")
        agent.sync_env_local("6.2")
        txt = agent.ENV_LOCAL.read_text()
        check(txt.count("ISAAC_PYTHON=") == 2 and txt.rstrip().endswith("# <<< Real_to_sim GUI <<<")
              and txt.index("/old/isaac51") < txt.index(str(agent.ISAAC62)) and "SCENE_RECONSTRUCTION_X=1" in txt,
              ".env.local: one 6.2 block at the end, own lines kept")
        agent.sync_env_local("5.1")
        check(agent.ENV_LOCAL.read_text() == "SCENE_RECONSTRUCTION_X=1\nISAAC_PYTHON=/old/isaac51/python.sh\n",
              ".env.local: block removed under 5.1")
        old_home = os.environ.get("HOME")
        os.environ["HOME"] = str(fake_home)
        try:
            found = agent.find_isaac_pythons(st)
            check(found[0][0] == str(agent.ISAAC62 / "bin/python") and "Isaac Sim 6.2.0.0 (" in found[0][1]
                  and agent.isaac_python(st) == found[0][0], "viewer prefers the 6.2 environment under 6.2")
            agent.save_settings({"isaac_profile": "5.1"})
            check(agent.find_isaac_pythons(agent.load_settings())[0][0] == str(isaac / "python.sh"),
                  "viewer prefers 5.1 under the 5.1 profile")
        finally:
            os.environ["HOME"] = old_home or ""
        agent.save_settings({"isaac_profile": "auto"})
        shutil.rmtree(agent.ISAAC62)

        # viewing a result from a PC logged in over SSH (MobaXterm): WebRTC stream instead of a window on the server
        ssh = {"SSH_CONNECTION": "10.1.2.3 51000 10.9.8.7 22", "DISPLAY": "localhost:10.0"}
        st = {"isaac_python": "/x/python.sh", "isaac_view": "auto"}
        cmd = agent.isaac_open_command(st, rd / "output/scene.usda", ssh)
        check(cmd[-3:] == ["--stream", "--public-ip", "10.9.8.7"], "SSH login: result streamed, address = SSH server")
        check("--stream" not in agent.isaac_open_command(st, None, {"DISPLAY": ":0"}), "desktop session: window")
        check("--stream" in agent.isaac_open_command(st, None, {}), "no display: stream")
        check("--stream" not in agent.isaac_open_command(dict(st, isaac_view="window"), None, ssh), "window forced")
        agent.save_settings({"isaac_view": "stream"})
        check(agent.load_settings()["isaac_view"] == "stream", "view mode saved")
        try:
            agent.save_settings({"isaac_view": "x"})
            check(False, "bad view mode refused")
        except ValueError:
            pass
        agent.save_settings({"isaac_view": "auto"})

        # stop
        s, d, _ = req(port, "POST", "/api/create", {"videos": [str(photo)], "task": "SLOW", "start": True})
        rid2 = json.loads(d)["id"]
        time.sleep(1.0)
        s, _, _ = req(port, "POST", "/api/delete", {"id": rid2})
        check(s == 400, "running run cannot be deleted")
        req(port, "POST", "/api/stop", {"id": rid2})
        wait_status(port, rid2, "stopped", 20)
        check(True, "stop ends the agent")
        s, d, _ = req(port, "POST", "/api/delete", {"id": rid2})
        check(s == 200 and not (agent.RUNS / rid2).exists(), "run deleted")

        # page
        s, d, _ = req(port, "GET", "/")
        check(s == 200 and b"Real <b>to Sim</b>" in d, "page served")
        server.shutdown()
        print("selftest passed")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(run())
