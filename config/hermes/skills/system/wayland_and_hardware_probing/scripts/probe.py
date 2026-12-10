#!/usr/bin/env python3
"""One-pass read-only snapshot of the Wayland session.

Usage: python3 probe.py [--json]

Sections: session env, compositor version/instances, monitors (hyprctl -j), GPU and
/dev/dri, failed user units, IPC sockets, package versions. Sections that cannot be
read are reported as unavailable instead of aborting. Exit codes: 0 ok, 2 nothing
readable (not a Wayland session). Stdlib only.
"""

import json
import os
import shutil
import subprocess
import sys


def run(cmd):
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=10, check=False)
        return res.stdout if res.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def session_env():
    keys = ("WAYLAND_DISPLAY", "XDG_SESSION_TYPE", "XDG_CURRENT_DESKTOP", "HYPRLAND_INSTANCE_SIGNATURE", "XDG_RUNTIME_DIR")
    return {k: os.environ.get(k, "") for k in keys}


def compositor():
    version = run(["hyprctl", "version"]).splitlines()
    instances = run(["hyprctl", "instances", "-j"])
    parsed = []
    if instances.strip().startswith("["):
        try:
            parsed = json.loads(instances)
        except json.JSONDecodeError:
            parsed = []
    return {
        "reachable": bool(version),
        "version": version[0] if version else "",
        "commit": next((line for line in version if line.startswith("Tag:")), ""),
        "instances": parsed,
    }


def monitors():
    raw = run(["hyprctl", "monitors", "-j"])
    if not raw.strip():
        return []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    keep = ("name", "description", "width", "height", "refreshRate", "scale", "x", "y", "focused")
    out = []
    for monitor in data:
        item = {k: monitor.get(k) for k in keep}
        ws = monitor.get("activeWorkspace") or {}
        item["workspace"] = ws.get("name", "")
        out.append(item)
    return out


def gpu():
    lspci = [line for line in run(["lspci"]).splitlines() if "VGA" in line or "3D controller" in line or "Display" in line]
    dri = sorted(os.listdir("/dev/dri")) if os.path.isdir("/dev/dri") else []
    drivers = []
    for node in dri:
        if node.startswith("card"):
            link = os.path.realpath(f"/dev/dri/{node}")
            drivers.append(os.path.basename(link))
    return {"lspci": lspci, "dri_nodes": dri, "drivers": sorted(set(drivers))}


def units():
    failed = [line for line in run(["systemctl", "--user", "--failed", "--no-legend", "--plain"]).splitlines() if line.strip()]
    return {"failed": failed, "failed_count": len(failed)}


def sockets():
    runtime = os.environ.get("XDG_RUNTIME_DIR", "")
    if not runtime or not os.path.isdir(runtime):
        return []
    names = []
    for name in sorted(os.listdir(runtime)):
        if any(key in name for key in ("wayland", "hyprland", "pipewire", "pulse", ".sock")):
            names.append(name)
    return names


def packages():
    total = len(run(["pacman", "-Q"]).splitlines())
    stack = {}
    for pkg in ("hyprland", "aquamarine", "quickshell", "hypridle", "hyprpaper"):
        line = run(["pacman", "-Q", pkg]).strip()
        if line:
            name, _, version = line.partition(" ")
            stack[name] = version
    foreign = run(["pacman", "-Qm"]).splitlines()
    return {"total": total, "stack": stack, "foreign": foreign, "foreign_count": len(foreign)}


def main() -> int:
    want_json = "--json" in sys.argv[1:]
    snapshot = {
        "session": session_env(),
        "compositor": compositor(),
        "monitors": monitors(),
        "gpu": gpu(),
        "units": units(),
        "sockets": sockets(),
        "packages": packages(),
    }

    if want_json:
        print(json.dumps(snapshot, indent=2))
        return 0 if snapshot["compositor"]["reachable"] else 2

    sess = snapshot["session"]
    print(f"session   {sess['XDG_SESSION_TYPE'] or '?'}  display={sess['WAYLAND_DISPLAY'] or '-'}  desktop={sess['XDG_CURRENT_DESKTOP'] or '-'}")
    print(f"compositor {snapshot['compositor']['version'] or 'unreachable (hyprctl could not connect)'}")
    for m in snapshot["monitors"]:
        print(f"monitor   {m['name']}  {m['width']}x{m['height']}@{m['refreshRate']}  scale {m['scale']}  ws {m['workspace']}  {'focused' if m['focused'] else ''}")
    for line in snapshot["gpu"]["lspci"]:
        print(f"gpu       {line.strip()}")
    print(f"dri       {', '.join(snapshot['gpu']['dri_nodes']) or 'none'}  drivers {', '.join(snapshot['gpu']['drivers']) or '-'}")
    print(f"units     {snapshot['units']['failed_count']} failed")
    for line in snapshot["units"]["failed"][:5]:
        print(f"          {line.strip()}")
    print(f"sockets   {len(snapshot['sockets'])} in $XDG_RUNTIME_DIR")
    print(f"packages  {snapshot['packages']['total']} installed, {snapshot['packages']['foreign_count']} foreign")
    for name, version in snapshot["packages"]["stack"].items():
        print(f"          {name} {version}")
    return 0 if snapshot["compositor"]["reachable"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
