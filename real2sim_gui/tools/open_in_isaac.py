"""Open a generated scene in the Isaac Sim GUI.

Run with Isaac Sim's own Python (the GUI does this for you when "결과 보기용 Isaac Sim" is set):
    <isaac-sim>/python.sh real2sim_gui/tools/open_in_isaac.py --usd runs/<run>/output/scene.usdz
Then press Play in Isaac Sim to start physics. Same as File > Open in the Isaac Sim app.
"""
import argparse
import os

parser = argparse.ArgumentParser()
parser.add_argument("--usd", help="scene to open; without it Isaac Sim starts with an empty stage")
parser.add_argument("--camera", default="/World/Camera", help="viewport camera if the scene has it")
parser.add_argument("--play", action="store_true", help="start the simulation right away")
args = parser.parse_args()
usd = os.path.abspath(args.usd) if args.usd else None

from isaacsim import SimulationApp  # noqa: E402  (must come before any omni import)

app = SimulationApp({"headless": False, "width": 1600, "height": 900})

import omni.usd  # noqa: E402

ctx = omni.usd.get_context()
if usd and not ctx.open_stage(usd):
    print(f"Could not open {usd}")
for _ in range(20):
    app.update()
stage = ctx.get_stage()
if stage is not None and stage.GetPrimAtPath(args.camera).IsValid():
    try:
        from omni.kit.viewport.utility import get_active_viewport
        get_active_viewport().camera_path = args.camera
    except Exception as exc:  # noqa: BLE001 - camera is a convenience
        print("camera not set:", exc)
if args.play:
    import omni.timeline
    omni.timeline.get_timeline_interface().play()
print(f"Opened {usd or 'an empty stage'}. Press Play to start physics. Close the window to exit.")
while app.is_running():
    app.update()
app.close()
