"""Texture assets for the scene's materials stage (recon.materials, recon.surfaces), without Python TLS.

    real2worlds2real/real2sim/envs/recon/bin/python real2sim_gui/tools/fetch_assets.py [--offline]
    (bash scripts/setup_assets.sh)

1. Procedural sets (assets.proc_textures: painted drywall, carpet tiles, vinyl, epoxy, laminate): generated offline,
   always. They are candidates of every wall and floor, so materials never runs out of candidates.
2. The CC0 Poly Haven scans and models (assets.polyhaven), downloaded with curl instead of Python's urllib: on a
   company network with a TLS-inspecting proxy, Python rejects the proxy's CA ("basic constraints not marked
   critical") while curl and git, which use the system's CA store, work. Same files, same index.json as upstream.
   A download that fails is skipped; the procedural sets still stand.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

R2S = Path(__file__).resolve().parents[2] / "real2worlds2real/real2sim"
sys.path.insert(0, str(R2S / "src"))
os.chdir(R2S)

from calibrated_scene_reconstruction.assets import polyhaven as ph  # noqa: E402
from calibrated_scene_reconstruction.core.paths import POLYHAVEN_DIR  # noqa: E402

UA = "calibrated_scene_reconstruction-datagen/0.1"


def curl(url, dst=None, timeout=180):
    cmd = ["curl", "-fsSL", "--retry", "2", "--max-time", str(timeout), "-A", UA, url]
    if dst is None:
        return subprocess.run(cmd, check=True, capture_output=True).stdout
    tmp = Path(str(dst) + ".part")
    subprocess.run(cmd + ["-o", str(tmp)], check=True, capture_output=True)
    tmp.replace(dst)


def get(url, dst):
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_size > 0:
        return
    try:
        curl(url, dst)
    except subprocess.CalledProcessError as exc:
        print(f"skip download {url}: {exc.stderr.decode(errors='replace').strip()[-200:]}", flush=True)


def files(asset):
    return json.loads(curl(f"https://api.polyhaven.com/files/{asset}", timeout=60))


def main():
    offline = "--offline" in sys.argv[1:]
    print("[assets] procedural texture sets (offline)", flush=True)
    sys.argv = [sys.argv[0]]
    from calibrated_scene_reconstruction.assets import proc_textures
    proc_textures.main()
    if not offline:
        print("[assets] Poly Haven textures and models (curl)", flush=True)
        ph.get, ph.files = get, files
        ph.main()
    tex = POLYHAVEN_DIR / "textures"
    n = sum(1 for d in tex.glob("*") if (d / "diff.jpg").exists()) if tex.exists() else 0
    print(f"[assets] {n} texture sets in {tex}", flush=True)
    sys.exit(0 if n else 1)


if __name__ == "__main__":
    main()
