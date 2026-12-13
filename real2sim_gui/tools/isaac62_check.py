"""Start this repository's Isaac Sim 6.2 headless once and check what the Real2Worlds2Real apps use.

    envs/isaac62/bin/python real2sim_gui/tools/isaac62_check.py      (scripts/setup_isaac62.sh runs it)

Prints the Isaac Sim version, the GPU it renders with, and whether the legacy core API (World, Articulation), the 6.x
URDF importer and Isaac Lab 3 import. A PhysX step on an empty world checks physics. Exit code 0 when all work.
"""
import os
import sys

os.environ.setdefault("OMNI_KIT_ACCEPT_EULA", "YES")
from isaacsim import SimulationApp  # noqa: E402

app = SimulationApp({"headless": True})
ok = True


def check(name, fn):
    global ok
    try:
        print(f"ok  {name}: {fn()}", flush=True)
    except Exception as exc:  # noqa: BLE001 - report every check
        ok = False
        print(f"--  {name}: {type(exc).__name__}: {exc}", flush=True)


def version():
    from isaacsim.core.version import get_version
    return get_version()[0]


def world():
    from isaacsim.core.api import World
    from isaacsim.core.prims import Articulation  # noqa: F401
    w = World(stage_units_in_meters=1.0)
    w.reset()
    for _ in range(10):
        w.step(render=False)
    return f"World + PhysX step at t={w.current_time:.3f}s"


def importer():
    from isaacsim.asset.importer.urdf import URDFImporter, URDFImporterConfig  # noqa: F401
    return "isaacsim.asset.importer.urdf.URDFImporter"


def lab():
    import importlib.metadata as m
    import isaaclab.app as la
    return f"isaaclab {m.version('isaaclab')} (launch_simulation: {hasattr(la, 'launch_simulation')})"


def gpu():
    import torch
    return f"torch {torch.__version__}, CUDA {torch.cuda.is_available()}" + \
        (f", {torch.cuda.get_device_name(0)}" if torch.cuda.is_available() else "")


check("Isaac Sim", version)
check("GPU", gpu)
check("core API", world)
check("URDF importer", importer)
check("Isaac Lab", lab)
print("isaac62 check " + ("passed" if ok else "FAILED"), flush=True)
app.close()
sys.exit(0 if ok else 1)
