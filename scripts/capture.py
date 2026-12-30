#!/usr/bin/env python3
"""Record only the already-open, sanitized demo screen. Never changes app or OS settings."""
import argparse
import json
import shutil
import signal
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path


def run(argv, timeout=30):
    return subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          timeout=timeout, check=True).stdout


def target(platform, device):
    if platform == "ios":
        data = json.loads(run(["xcrun", "simctl", "list", "devices", "booted", "-j"]))
        devices = [obj["udid"] for group in data["devices"].values() for obj in group
                   if obj["state"] == "Booted"]
    else:
        rows = run(["adb","devices"]).decode().splitlines()
        devices = [row.split()[0] for row in rows if len(row.split()) == 2 and row.split()[1] == "device"]
    if device:
        if device not in devices:
            raise ValueError("The selected device is unavailable or unauthorized.")
        return device
    if len(devices) != 1:
        raise ValueError("Provide --device from 'xcrun simctl list devices booted' or 'adb devices'.")
    return devices[0]


def ios(udid, path, seconds):
    cmd = ["xcrun", "simctl", "io", udid]
    if not seconds:
        run(cmd + ["screenshot", "--type=png", str(path)])
        return
    proc = subprocess.Popen(cmd + ["recordVideo", "--codec=h264", str(path)],
                            stdin=subprocess.DEVNULL, start_new_session=True)
    try:
        try:
            proc.wait(timeout=seconds)
            raise ValueError("Simulator video capture ended early. Check simctl output.")
        except subprocess.TimeoutExpired:
            proc.send_signal(signal.SIGINT)
            proc.wait(timeout=20)
            if proc.returncode not in (0, -signal.SIGINT, 130):
                raise ValueError(f"Simulator recording failed with code {proc.returncode}")
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def android(serial, path, seconds):
    cmd = ["adb", "-s", serial]
    if not seconds:
        path.write_bytes(run(cmd + ["exec-out", "screencap", "-p"]))
        return
    # Keep transient footage outside the photo library. Delete only our random file.
    remote = f"/data/local/tmp/aso-{uuid.uuid4().hex}.mp4"
    try:
        run(cmd + ["shell", "screenrecord", "--time-limit", str(seconds), remote], seconds+30)
        run(cmd + ["pull", remote, str(path)], 180)
    finally:
        try:
            run(cmd + ["shell","rm","-f",remote])
        except (OSError, subprocess.SubprocessError):
            print(f"Check for residual capture on the test device at {remote}", file=sys.stderr)


def capture(platform, action, dest, device=None, seconds=25):
    dest = Path(dest).absolute()
    if action not in ("record","screenshot") or platform not in ("ios","android"):
        raise ValueError("Choose ios or android and record or screenshot")
    suffix = ".mp4" if action == "record" else ".png"
    if dest.suffix.lower() != suffix or dest.exists() or dest.is_symlink():
        raise ValueError(f"Choose a new {suffix} file")
    if not 1 <= seconds <= 180:
        raise ValueError("Use 1–180 seconds")
    if action == "record" and not shutil.which("ffprobe"):
        raise ValueError("Install FFmpeg with ffprobe to verify recording integrity")
    identity = target(platform,device)
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as wd:
        local = Path(wd) / ("capture" + suffix)
        tool = ios if platform == "ios" else android
        tool(identity, local, seconds if action == "record" else None)
        if action == "record":
            data = json.loads(run(["ffprobe", "-v","error","-protocol_whitelist","file",
                                   "-f","mov","-select_streams","v:0","-show_entries",
                                   "stream=width,height,nb_frames,duration","-of","json",str(local)]))
            if not data["streams"] or int(data["streams"][0].get("nb_frames",0)) < 2:
                raise ValueError("Recording has no playable motion. Repeat with activity on screen.")
        else:
            with local.open("rb") as f:
                if f.read(8) != b"\x89PNG\r\n\x1a\n":
                    raise ValueError("Capture failed. Expected a PNG screenshot.")
        with dest.open("xb") as output, local.open("rb") as source:
            shutil.copyfileobj(source, output)
    return str(dest)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("platform",choices=["ios","android"])
    p.add_argument("action",choices=["screenshot","record"])
    p.add_argument("dest")
    p.add_argument("--device",help="Booted simulator UDID or authorized adb serial")
    p.add_argument("--seconds",type=int,default=25,help="Recording duration from 1 through 180")
    try:
        print(capture(**vars(p.parse_args())))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(f"Capture error: {exc}")
