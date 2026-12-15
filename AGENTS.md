# AGENTS.md — install and run the Real to Sim GUI

You are an AI coding agent (Claude Code or similar). A person pointed you at this file, usually with a message like
"Read https://github.com/Seungtae451/Real_to_sim/blob/main/AGENTS.md and follow it to install and run it."
Do the steps below yourself, in order, without asking the person unless a step says **ASK**.
Talk to the person in the language they wrote to you in (Korean by default for this repository).

What this repository is: a local browser GUI (`http://127.0.0.1:7880/`). The person drops in a video of a real room,
and the GUI runs a Claude Code agent (with the person's own Anthropic API key or Claude subscription login) that drives
the open-source Real2Worlds2Real pipeline (git submodule `real2worlds2real/`) and returns an Isaac Sim scene
(`scene.usdz`, Isaac Sim 5.1 or 6.2).
Install = `git clone --recursive` + `bash scripts/setup.sh`. Run = `bash scripts/run_gui.sh`.

Rules for the whole task:
- Do not run `sudo` yourself. When a step needs it, give the person the exact command and continue with what does not need it.
- Never ask the person to paste their Anthropic API key into this chat, and never write it into a file or command.
  They type it into the GUI themselves (Step 6).
- Do not delete or overwrite an existing folder you did not create in this task without **ASK**.
  Never delete `runs/` (the person's jobs and results) or `settings.json`.
- Do not change shell profiles, git config, or system settings.
- Report exactly what you did and what you verified. If a step failed, say so with the last lines of its output.

---

## Step 1 — Find out where you are running

Run:

```bash
uname -sm; cat /etc/os-release 2>/dev/null | grep -E '^(NAME|VERSION_ID)='
echo "HOME=$HOME  PWD=$PWD"
echo "SSH_CONNECTION=${SSH_CONNECTION:-none}  DISPLAY=${DISPLAY:-none}  WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-none}"
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader 2>/dev/null || echo "no nvidia-smi"
for c in git python3 curl docker tmux bwrap conda claude; do printf '%-8s %s\n' "$c" "$(command -v $c || echo MISSING)"; done
df -h "$HOME" | tail -1
curl -sI --max-time 10 https://pypi.org/simple/ >/dev/null && echo "pypi: reachable" || echo "pypi: NOT reachable"
curl -sI --max-time 10 https://github.com >/dev/null && echo "github: reachable" || echo "github: NOT reachable"
```

Decide with these rules (several can apply):

| Situation | What it means |
|---|---|
| `uname` is not `Linux x86_64` (Windows, macOS, PowerShell, ARM) | **Not supported.** Stop and tell the person: this tool needs a Linux x86_64 machine with an NVIDIA RTX GPU (Isaac Sim 5.1). Suggest running these steps on their Linux GPU server. |
| `SSH_CONNECTION` is set, or `DISPLAY` and `WAYLAND_DISPLAY` are both `none` | **Remote server / headless.** Start the GUI with `--no-browser` and give the person the SSH tunnel command in Step 7. |
| `DISPLAY` or `WAYLAND_DISPLAY` is set and no `SSH_CONNECTION` | **Local PC with a desktop.** You may open the browser for them in Step 5. |
| `pypi: NOT reachable` | **Company / offline network.** Go to Step 3a before running setup. |
| `github: NOT reachable` | The clone and the submodule cannot be fetched. Stop and tell the person (see Troubleshooting). |
| `no nvidia-smi` | No NVIDIA GPU or driver. Setup and the GUI still work, but scenes cannot be built. Continue, and say so in the report. |
| `git` is MISSING | Tell the person to run `sudo apt-get install -y git`, then continue after they confirm. |
| `bwrap` is MISSING | Continue. Collect `sudo apt-get install -y bubblewrap` for the report (the pipeline needs it). |
| less than ~30 GB free | Do the basic install, but skip `--isaac` in Step 4 and tell the person why. |

## Step 2 — Get the code

Default location: `$HOME/Real_to_sim`. If the person is already inside a clone of this repository, use that one.

```bash
DIR="$HOME/Real_to_sim"
if [ -d "$DIR/.git" ]; then
  git -C "$DIR" remote get-url origin        # must be github.com/Seungtae451/Real_to_sim(.git)
  git -C "$DIR" pull --ff-only
  git -C "$DIR" submodule update --init --depth 1 real2worlds2real
else
  git clone --recursive https://github.com/Seungtae451/Real_to_sim.git "$DIR"
fi
cd "$DIR" && git log --oneline -1 && git submodule status
```

- If `$DIR` exists but its origin is a different repository, or it is not a git clone, do not touch it: use
  `DIR="$HOME/Real_to_sim_gui"` instead and run the block again.
- If `git pull --ff-only` fails because the person has local edits, **ASK** before doing anything else with that clone.
- Success: `git submodule status` shows a commit hash in front of `real2worlds2real` (no leading `-`).
- The clone takes about 1 minute (the RB-Y1 and DG-5F-M meshes are in the repository).

## Step 3 — Install

### 3a. Only on a company / offline network

`setup.sh` downloads Python packages from PyPI. If PyPI is not reachable, find the company mirror and CA bundle the
machine already uses, without asking first:

```bash
pip config list 2>/dev/null; cat ~/.config/pip/pip.conf ~/.pip/pip.conf /etc/pip.conf 2>/dev/null | grep -iE 'index-url|cert'
env | grep -iE '^(PIP_INDEX_URL|UV_DEFAULT_INDEX|SSL_CERT_FILE|REQUESTS_CA_BUNDLE|HTTPS?_PROXY)=' 
```

If you find an index URL, use it as `PYPI_MIRROR`, and a CA file as `SSL_CERT_FILE`, in front of every `setup.sh` command below.
If you find nothing, **ASK** once for the company PyPI mirror URL and (if they use one) the company CA bundle path.

### 3b. Basic install (always)

```bash
cd "$DIR"
bash scripts/setup.sh 2>&1 | tee setup.log | tail -45
# company network example:  PYPI_MIRROR=https://<mirror>/.../simple SSL_CERT_FILE=/path/ca.pem bash scripts/setup.sh ...
```

What it does (safe to re-run): submodule check → uv (from `wheels/tools/` if missing, no network) → Python 3.12 `.venv`
→ Real2Worlds2Real host packages → Claude Code CLI (official installer, only if `claude` is missing) → Blender 4.5 LTS
(official build, SHA256 checked) → checks → built-in self-test with a fake agent. On a fast network it takes 1–5 minutes.

**Success:** the output contains `selftest passed` and ends with `==> Done. Start the GUI with:  bash scripts/run_gui.sh`.

Yellow warnings do not fail the setup. Collect them for the report:
- `bubblewrap missing` → the person runs `sudo apt-get install -y bubblewrap`.
- `No NVIDIA GPU / driver found` → expected on a machine without a GPU.
- `Blender download failed` → `download.blender.org` is blocked; see Troubleshooting.
- `Claude Code is not installed` → see Troubleshooting.

## Step 4 — Isaac Sim (needed to build scenes)

Skip this step, and say so in the report, if there is no NVIDIA GPU, `docker` is missing, or disk space is short.

Check first: if the person already has Isaac Lab 2.3 installed (look for `isaaclab.sh` in `~/IsaacLab`, `~/isaaclab`,
or a path they mention), do **not** pull the image. Tell them to set **Isaac 실행 방식 = local** and the Isaac Lab path
in the GUI settings.

Otherwise pull the docker image (about 20 GB, can take 10–40 minutes; tell the person it is downloading):

```bash
cd "$DIR" && bash scripts/setup.sh --isaac 2>&1 | tail -15
docker image inspect --format '{{.Id}}' nvcr.io/nvidia/isaac-lab:2.3.0 && echo "isaac image OK"
```

**Success:** `isaac image OK`.

If Isaac Sim 5.1 crashes on this PC (e.g. its RTX renderer segfaults at start with a newer NVIDIA driver) or the person
asks for Isaac Sim 6.2, do not pull the image and do not change the driver: run `bash scripts/setup.sh --isaac62` instead.
It installs Isaac Sim 6.2 + Isaac Lab 3 into `envs/isaac62/` of this folder only (~20 GB; docs/MANUAL.md section 2.6).
**Success:** `isaac62 check passed`.

Do **not** run `bash scripts/setup.sh --full` (metric-route environment via scripts/setup_recon.sh, prebuilt wheels in wheels/recon, ~10-30 min, gated Hugging Face weights)
unless the person asked for 정밀 모드 / metric reconstruction. When you do and this machine uses Isaac Sim 6.2, run
`bash scripts/setup.sh --full --isaac62` (plain `--full` also pulls the 5.1 docker image). `--full` also prepares the
scene material textures (`scripts/setup_assets.sh`, downloads with curl, so it works where Python TLS fails behind a
company proxy).

## Step 5 — Start the GUI

The agent jobs run as children of the GUI process, so the GUI must keep running after your session ends.
Start it in `tmux` when available:

```bash
cd "$DIR"
PORT=7880
# Already running? Reuse it.
if curl -s --max-time 3 "http://127.0.0.1:$PORT/api/state" | grep -q '"checks"'; then
  echo "GUI already running on $PORT"
else
  if command -v tmux >/dev/null; then
    tmux new-session -d -s real2sim "bash scripts/run_gui.sh --no-browser --port $PORT"
  else
    nohup setsid bash scripts/run_gui.sh --no-browser --port $PORT > gui.log 2>&1 < /dev/null &
  fi
  sleep 5
fi
curl -s -o /dev/null -w "HTTP %{http_code}\n" "http://127.0.0.1:$PORT/"
```

**Success:** `HTTP 200`.

- If nothing answers and the log (`tmux capture-pane -pt real2sim` or `gui.log`) shows `OSError: [Errno 98] Address already in use`,
  another program owns port 7880: run the block again with `PORT=7881` (and use that port everywhere below).
- On a **local PC with a desktop** (Step 1), open it for the person: `xdg-open "http://127.0.0.1:$PORT/" >/dev/null 2>&1 || true`.

## Step 6 — Read the environment check

The GUI checks the machine in the background a few seconds after it starts. Read the result:

```bash
sleep 10
curl -s "http://127.0.0.1:$PORT/api/state" | "$DIR/.venv/bin/python" -c '
import sys, json
d = json.load(sys.stdin)
for c in d["checks"]:
    print(("OK  " if c["ok"] else "--  ") + c["need"].ljust(9) + c["label"] + ": " + c["detail"][:70] + ("" if c["ok"] else "   fix: " + c["hint"]))'
```

If `checks` is empty, wait 10 seconds and run it again. How to read it:

| `need` | Meaning |
|---|---|
| `required` | Must be OK before any run. `Claude 인증` may be `--` now: the person enters a key or token in the GUI, or logs in (below). |
| `quick` | Needed to build scenes (Blender, bubblewrap, GPU, Isaac Sim). |
| `metric` | Only for 정밀 모드 (`setup.sh --full`). `--` is fine otherwise. |
| `optional` | Only for the **Isaac Sim에서 열기** button. |

For every `--` row except the API key and `metric` / `optional`, try the `fix:` command yourself if it needs no `sudo`
(for example `bash scripts/setup.sh`), then run this step again. Put the rest in the report.

Claude auth, one of three (MANUAL section 10.1): an API key `sk-ant-api...`, or a subscription token `sk-ant-oat...` from
`claude setup-token`, typed into the GUI's top bar → **적용** → **확인**; or no key at all and the `claude` login on this
machine (`claude auth login`, a Pro/Max/Team/Enterprise account), shown as **Claude 로그인 사용**. If
`ANTHROPIC_API_KEY` was set when the GUI started, the GUI uses it. Do not ask for a key or token, and do not run
`claude auth login` for the person: they do it themselves in a terminal.

## Step 7 — Tell the person

Report in their language, briefly:

1. **Where and what:** install folder, commit (`git log --oneline -1`), and the results: `selftest passed`, Isaac image, GUI `HTTP 200` on which port.
2. **How to open it:**
   - Local PC: `http://127.0.0.1:<PORT>/` (you opened it, or they open it).
   - Remote server: on **their own PC** run `ssh -N -L <PORT>:127.0.0.1:<PORT> <user>@<this server>` and open
     `http://localhost:<PORT>/`. Fill in the user name and host name if you know them (`whoami`, `hostname -f`).
3. **Environment check:** the table from Step 6, and for each remaining `--` row the exact command they must run
   (the `sudo` ones, e.g. `sudo apt-get install -y bubblewrap`).
4. **Next steps for them:** enter a Claude API key or subscription token (`claude setup-token`) in the top bar → **적용** →
   **확인**, or leave it empty after `claude auth login` on this machine; drop a video, write the task,
   press **시뮬레이션 만들기 시작**. Mention that runs cost money on their API account (or use their subscription limits) (default cap: 30 USD per run, in settings)
   and take tens of minutes to hours. Filming tips: `docs/MANUAL.md` section 4.
5. **Running in the background:** the GUI runs in tmux session `real2sim` (`tmux attach -t real2sim` to see it,
   Ctrl+C there to stop it) or via `nohup` (stop it with `pkill -f real2sim_gui.py`). Restart: `bash scripts/run_gui.sh`.
6. **Viewing results over SSH** (MobaXterm etc.): the Isaac Sim window does not reach their PC through X11. On the server:
   `bash scripts/view_scene.sh runs/<작업>/output/scene.usdz`, then connect the Isaac Sim WebRTC Streaming Client on their
   PC to the server address it prints (TCP 49100, UDP 47998); `--vnc` if UDP is blocked (docs/MANUAL.md section 8.1).
7. **Update later:** `cd <DIR> && git pull && git submodule update --init --depth 1 real2worlds2real && bash scripts/setup.sh`.

---

## Troubleshooting

| Symptom | Do this |
|---|---|
| `git clone` fails with a certificate error | Do not disable TLS checks. Ask the person for the company CA bundle and retry with `GIT_SSL_CAINFO=/path/ca.pem git clone ...`. |
| `git clone` / submodule fetch fails: network, 403 | GitHub is not reachable from this machine. Tell the person; there is no offline path for the `real2worlds2real` submodule. |
| `Package install failed` in setup | Company network: rerun with `PYPI_MIRROR=...` and, if needed, `SSL_CERT_FILE=...` (Step 3a). |
| `Could not get Python 3.12` | Ubuntu 24.04: tell the person `sudo apt-get install -y python3.12`. Or use Python 3.11: `PYTHON=/usr/bin/python3.11 bash scripts/setup.sh`. |
| `Real2Worlds2Real needs Python 3.11 or 3.12 (got ...)` | `rm -rf .venv` (it was created by setup, safe to remove) and rerun with `PYTHON=/usr/bin/python3.12`. |
| Foreign packages / import errors mentioning ROS or conda paths | setup and run scripts already ignore `PYTHONPATH`. Make sure you started them with `bash scripts/...`, not with `python` directly. |
| `Blender download failed` | `download.blender.org` is blocked. Tell the person to install Blender 4.5 LTS themselves and set its path in the GUI settings (**설정 → Blender** 칸). Rerun later with `bash scripts/setup.sh`. |
| `Claude Code is not installed` | The installer at `claude.ai/install.sh` was blocked. Try `npm install -g @anthropic-ai/claude-code` if `npm` (Node.js 22+) exists; otherwise tell the person. If `claude` is installed but not on `PATH`, write its full path into `settings.json` in the repository root as `"claude": "/full/path/to/claude"` (create the file as `{"claude": "..."}` if it does not exist; keep other keys), then restart the GUI. |
| `docker pull failed` | If it says unauthorized: the person runs `docker login nvcr.io` (NGC API key), then `bash scripts/setup.sh --isaac` again. If `permission denied ... docker.sock`: the person must be in the `docker` group (`sudo usermod -aG docker $USER`, then log in again). |
| bubblewrap row `--` although installed | Ubuntu 24.04 blocks unprivileged user namespaces. The person runs `sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0`. |
| `Address already in use` | Another program uses the port: use `--port 7881` (Step 5). |
| Browser shows "connection refused" over SSH | The tunnel must be opened on the person's PC, not on the server, and the GUI must still be running (`tmux ls`). |
| Self-test line without `ok` | Send the person the last 40 lines of `setup.log`; do not edit the repository's code to make it pass. |

More symptoms and fixes for the person: `docs/MANUAL.md` section 12.
