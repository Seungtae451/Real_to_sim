# Real to Sim GUI — design

## Intent
Film a real place where a robot should work, give the GUI the video and a Claude API key, and get a simulation scene
that opens and runs in NVIDIA Isaac Sim. Same look and run model as the user's other GUIs (subtask_labeling_gui,
Image_Augmentation_GUI, Supermimic_GUI).

## Source of truth: reuse, do not rebuild (user's top priority)
- Upstream: **Real2Worlds2Real** (github.com/real2worlds2real/real2worlds2real, arXiv 2611.31098; UC Berkeley, UIUC,
  CMU, NVIDIA; MIT code). The user remembered it as "a US university real-to-sim-to-real project built with GPT Astra".
  Input: photos / walk-around video + task text. Output: accepted USD(Z) scene for Isaac Sim 5.1 (PhysX) with a
  delivery record. Pinned as an unmodified git submodule (shallow, `ignore = dirty` for the editable install).
- Upstream is agent-driven (AGENTS.md + skills). Its MODEL_CONNECTION.md names "your existing Codex/Claude
  conversation" as the preferred entry (`real2sim-harness task ...`, no nested model). So the GUI does not reimplement
  reconstruction: it runs **Claude Code headless** as that task agent.
- Considered and not chosen: OpenReal2Sim (MIT, Isaac Lab, but no agent/LLM loop and Docker-first), LiteReality-Agent
  (Apache-2.0, needs an iOS scanner app, MuJoCo only), Agentic Real2Sim / Real2Gym (MuJoCo, no code).

## Run model
- stdlib `http.server` on 127.0.0.1:7880, `page.html` (same dark theme and 3-column layout), Host check against DNS
  rebinding, JSON POST only; raw-byte upload requires `X-Real2Sim: 1` (forces a CORS preflight).
- One run = `runs/<id>/` (input, prompt.md, stream.jsonl, events.jsonl, harness/, work/, output/).
- Agent: `claude --bare --strict-mcp-config -p <prompt> --output-format stream-json --verbose --model M
  --permission-mode acceptEdits --allowedTools ... --add-dir runs/<id> [--max-budget-usd N] [--resume SID]`,
  cwd = submodule, env = upstream `env.sh` equivalent + `.venv/bin` + Blender + `REAL2SIM_ISAAC_*`.
  `--bare`: auth strictly by ANTHROPIC_API_KEY; none of the person's hooks/plugins/MCP/CLAUDE.md leak in. Its toolset
  is Bash/Read/Edit, which is all the CLI-driven pipeline needs.
- Auth mode follows the key field: `sk-ant-api...` → API key + `--bare`; `sk-ant-oat...` (`claude setup-token`) →
  `CLAUDE_CODE_OAUTH_TOKEN`; empty → the machine's `claude auth login` (checked with `claude auth status --json`).
  `--bare` never reads OAuth. Token runs use `--setting-sources project,local` (no user-level hooks/plugins). Login
  runs keep user settings, because the login can live there (apiKeyHelper or env in ~/.claude/settings.json).
  Both use `--strict-mcp-config` and drop `ANTHROPIC_API_KEY` from the env so it cannot win over the login.
  Subscription check = one `claude -p` call on Haiku with no tools.
- 정밀 모드 install (`setup.sh --full` → `scripts/setup_recon.sh`): upstream setup_env.sh's steps and pins, local first.
  `wheels/recon/` holds what company networks fail on: sdist-only packages (fvcore, iopath, antlr4) and git-pinned ones
  (pipeline, utils3d, utils3d-moge) as py3 wheels; kaolin (NVIDIA's cp311 build); pytorch3d and nvdiffrast built with
  CUDA 12.8 for sm_86/89/120(+PTX) against torch 2.7.0. The lock's `@ git+` lines are rewritten to `==` pins and resolved
  with `--find-links wheels/recon`; `UV_INDEX_STRATEGY=unsafe-best-match` for split mirrors. Other GPUs (compute_cap) or
  `R2S_BUILD_CUDA=1` fall back to source builds with an installed CUDA 12.8 toolkit (or conda when allowed).
- Result viewer: `find_isaac_pythons()` looks for Isaac Sim python.sh in common install places (standalone, Omniverse
  launcher, /isaac-sim, /opt, Isaac Lab `_isaac_sim`, ISAACSIM_PATH) and for pip `isaacsim` in conda / venv envs; the
  setting wins, else the first found of the selected Isaac Sim version (envs/isaac62 first under 6.2).
  `/api/isaac/find` lists them; `/api/open_isaac` without a run starts it empty.
- Remote viewing (`isaac_view`: auto | window | stream). Over SSH a Kit window lands on the server's own display or a
  forwarded X display that cannot carry the RTX/Vulkan viewport. Stream mode runs `open_in_isaac.py --stream`:
  `SimulationApp(headless=True, hide_ui=False)` + `omni.kit.livestream.app` (WebRTC, TCP 49100 signaling, UDP 47998
  media, `primaryStream/publicIp` = the address the SSH login reached, from `SSH_CONNECTION`). Auto = stream when the
  GUI runs inside an SSH login or without DISPLAY. `scripts/view_scene.sh` is the terminal entry; `--vnc` is the
  TCP-only fallback (Xvnc, or Xvfb + x11vnc, bound to 127.0.0.1, viewed through MobaXterm's SSH-gateway VNC).
- Isaac Sim 6.2 profile (`isaac_profile`: auto | 5.1 | 6.2; auto = 6.2 when envs/isaac62 exists). For PCs where
  5.1's RTX renderer crashes with a newer driver. `scripts/setup_isaac62.sh` (`setup.sh --isaac62`) builds a
  repository-local uv env envs/isaac62 (Python 3.12, isaacsim[all,extscache]==6.2.0.0 + isaaclab==3.0.0 with Isaac
  Lab's uv overrides, vendored in wheels/isaac62; PyPI-only fallback drops the NVIDIA-only opencv build and the Kit
  extension caches), a stand-in `isaaclab.sh -p` for upstream `run_isaac_lab3.sh` (local runtime), and applies
  patches/real2worlds2real-isaac62.patch: `apps/robot_build.py` imports URDFs with the 6.x `URDFImporter` (Physics
  variant physx, flattened to the 5.1 layout: articulation root on the default prim, world-anchored root_joint;
  URDF capsules become cylinder + 2 spheres since urdf-usd-converter drops them) and the hardcoded '5.1' simulator
  checks go through `core/sim_profile.py` (REAL2SIM_ISAAC_PROFILE). Not changed: contact_report_compat (tied to the
  inspected 5.1 PhysX source), particle cloth / NuRec routes (5.1 only upstream). The agent gets
  REAL2SIM_ISAAC_PROFILE=6.2, REAL2SIM_SIM_RUNTIME=local, REAL2SIM_ISAACLAB_ROOT, ISAAC_RUNTIME=host, ISAAC_PYTHON, and
  a marked block at the end of real2sim/.env.local (tools/run_isaac.sh sources it after the environment).
  Isaac Sim 6.2 still ships isaacsim.core.api / prims / utils (extsDeprecated, enabled by the base app), so the
  upstream apps' 5.x API calls keep working.
- Prompt (`prompt_template.md`): read AGENTS.md → use-real2sim; inspect frames first; route metric (twin-capture,
  needs envs/recon) or quick (`task init --scene --scene-runner`); never ask, record decisions; never fake acceptance;
  no sudo; on missing prerequisites write BLOCKED.md (Korean) and stop; fixed deliverables in output/ (scene.usdz,
  delivery.json, previews/, summary.md in Korean, result.json).
- Scene runner config: upstream `examples/scene-physx51-runner.json` with the real launcher path, per run.
- Follow-ups resume the same Claude session; stop = SIGINT → SIGTERM → SIGKILL on the process group.
- 크기 기준 (`scale_ref`): `auto`, `board_a4` / `board` (ChArUco, `scale: board`), `robot` (`robot_visual`, its gates
  unchanged), `approx`. `approx` is the person's explicit choice to finish without verified scale: upstream's documented
  `scale: robot_parts` (URDF part widths, robots/<id>/scale_refs.json installed to configs/robots/scale_refs/; RB-Y1:
  the wheeled base, pose-independent) or else `scale: prior` (depth-model metre, "the report marks the scale
  unverified") with the pipeline's no-readout robot
  placement (`scene.capture.robot_carve` from the target robot's silhouettes), in a derivative session so the
  abstained `robot_visual` attempt stays intact. No gate, threshold or frame selection is changed and no
  `metric_scale` claim is made. The "찾은 로봇으로 계속" button sends a follow-up with `scale_ref: approx`
  (`/api/followup`), which updates the run's request and prefixes the prompt with the new rules.
- API key: memory only, optional `~/.config/real2sim_gui/anthropic_key` (0600); redacted from every log line;
  `ANTHROPIC_API_KEY` in the shell wins. API key check = GET api.anthropic.com/v1/models.

## Packaging
- `scripts/setup.sh`: submodule → uv (vendored wheel, as in Image_Augmentation_GUI) → Python 3.12 `.venv` → upstream
  host packages (`real2sim[vision,video,simulation,scene,fitting,dev]` editable, policy_development, end_to_end) →
  Claude Code (official installer, npm fallback) → Blender 4.5 (upstream `setup_blender.sh`) → `--isaac` docker pull
  `nvcr.io/nvidia/isaac-lab:2.3.0` → `--isaac62` envs/isaac62 → `--full` upstream `setup_env.sh` (metric GPU env) → checks
  → selftest.
- Unlike Image_Augmentation_GUI, upstream deps are not vendored: they are many, platform-specific, and come with
  Isaac/Blender downloads that need the network anyway. The GUI itself is stdlib only.

## Verified here (cloud container: no GPU, no Blender download, no Isaac Sim, no bubblewrap)
- setup.sh host part (submodule, uv, venv, upstream packages, real2sim-harness CLI) and environment checks.
- selftest with a fake `claude`: upload/path, run creation, command line, stream-json parsing, key redaction, outputs,
  follow-up resume, stop, delete, Range, guards.
- Real Claude Code 2.1.341 CLI accepts the exact flags; a bogus key yields a clean "failed" run with the auth error shown.
- Browser walk-through (Playwright) of the form and run views, no console errors.

## Open risks
- Never run end to end on a real capture (no GPU here). First real run will tell whether the prompt needs tuning
  (route choice, scene-runner config, Isaac runtime mounts, time and cost per scene).
- Upstream evolves quickly; the prompt points at its doc paths (AGENTS.md, use-real2sim, twin-*). Re-check on bump.
- Docker-run Isaac writes root-owned files on some hosts (upstream note).
