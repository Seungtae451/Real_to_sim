"""Open a generated scene in the Isaac Sim GUI.

Run with Isaac Sim's own Python (the GUI does this for you when "결과 보기용 Isaac Sim" is set):
    <isaac-sim>/python.sh real2sim_gui/tools/open_in_isaac.py --usd runs/<run>/output/scene.usdz
Then press Play in Isaac Sim to start physics. Same as File > Open in the Isaac Sim app.

On a server you reach over SSH (MobaXterm etc.) add --stream: Isaac Sim runs without a window on the server and
streams its full GUI over WebRTC. Connect from your own PC with NVIDIA's "Isaac Sim WebRTC Streaming Client" to the
address this script prints (needs TCP 49100 and UDP 47998 from your PC to the server). scripts/view_scene.sh wraps this.
"""
import argparse
import os
import socket

parser = argparse.ArgumentParser()
parser.add_argument("--usd", help="scene to open; without it Isaac Sim starts with an empty stage")
parser.add_argument("--camera", default="/World/Camera", help="viewport camera if the scene has it")
parser.add_argument("--play", action="store_true", help="start the simulation right away")
parser.add_argument("--stream", action="store_true", help="no window here; stream the GUI to a WebRTC client")
parser.add_argument("--public-ip", default="", help="server address the client connects to (default: detected)")
parser.add_argument("--signal-port", type=int, default=49100, help="WebRTC signaling port (TCP)")
parser.add_argument("--stream-port", type=int, default=47998, help="WebRTC media port (UDP)")
args, _ = parser.parse_known_args()
usd = os.path.abspath(args.usd) if args.usd else None


def server_ip():
    """The address an SSH client reached this machine on, else the address of the default route."""
    parts = os.environ.get("SSH_CONNECTION", "").split()
    if len(parts) >= 3 and parts[2] not in ("127.0.0.1", "::1"):
        return parts[2]
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))   # no packet is sent; this only picks the outgoing interface
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


from isaacsim import SimulationApp  # noqa: E402  (must come before any omni import)

if args.stream:
    ip = args.public_ip or server_ip()
    ls = "/exts/omni.kit.livestream.app/primaryStream"
    app = SimulationApp({"headless": True, "hide_ui": False, "width": 1600, "height": 900,
                         "window_width": 1920, "window_height": 1080,
                         "extra_args": [f"--{ls}/publicIp={ip}", f"--{ls}/signalPort={args.signal_port}",
                                        f"--{ls}/streamPort={args.stream_port}"]})
    app.set_setting("/app/window/drawMouse", True)
    for key, val in (("publicIp", ip), ("signalPort", args.signal_port), ("streamPort", args.stream_port)):
        app.set_setting(f"{ls}/{key}", val)
    import omni.kit.app  # noqa: E402

    if not omni.kit.app.get_app().get_extension_manager().set_extension_enabled_immediate("omni.kit.livestream.app", True):
        print("STREAM FAILED: could not enable omni.kit.livestream.app (is it in this Isaac Sim's extension cache?)",
              flush=True)
else:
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
if args.stream:
    print(f"STREAM READY: Isaac Sim WebRTC Streaming Client -> server {ip} "
          f"(TCP {args.signal_port}, UDP {args.stream_port}). One client at a time. "
          "Quit with File > Exit in the stream, or Ctrl+C here.", flush=True)
print(f"Opened {usd or 'an empty stage'}. Press Play to start physics. Close the window to exit.", flush=True)
while app.is_running():
    app.update()
app.close()
