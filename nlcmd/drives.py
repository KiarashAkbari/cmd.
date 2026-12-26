"""Find Windows / USB partitions that aren't mounted yet, so "mount drive D" works."""
import json
import re
import subprocess

FS_TYPES = {"ntfs": "ntfs3", "exfat": "exfat", "vfat": "vfat"}
MIN_SIZE = 1 << 30  # skip partitions under 1 GB (Windows recovery, EFI)


def _lsblk():
    try:
        out = subprocess.run(["lsblk", "-J", "-b", "-o", "NAME,PATH,SIZE,FSTYPE,LABEL,MOUNTPOINTS"],
                             capture_output=True, text=True, timeout=5).stdout
        return json.loads(out)
    except (OSError, ValueError, subprocess.SubprocessError):
        return {"blockdevices": []}


def _walk(devs):
    for d in devs:
        yield d
        yield from _walk(d.get("children") or [])


def unmounted(data=None):
    """Unmounted NTFS/exFAT/FAT partitions >= 1 GB, largest first."""
    data = data or _lsblk()
    found = []
    for d in _walk(data.get("blockdevices", [])):
        mps = [m for m in (d.get("mountpoints") or []) if m]
        if d.get("fstype") in FS_TYPES and not mps and int(d.get("size") or 0) >= MIN_SIZE:
            found.append(d)
    return sorted(found, key=lambda d: -int(d["size"]))


def letter(text):
    m = re.search(r"\b(?:drive|disk|partition)\s+([a-z])\b|\b([a-z]):?\s+drive\b|\b([a-z]):(?:\s|$)", text, re.I)
    return next((g for g in m.groups() if g), "").lower() if m else ""


def _gb(d):
    return f"{int(d['size']) / (1 << 30):.0f} GB"


def mount_command(text, data=None):
    """Return (command, note) or (None, reason)."""
    parts = unmounted(data)
    if not parts:
        return None, "No unmounted Windows or USB partitions found. Run: lsblk -e7 -f"
    p = parts[0]
    l = letter(text)
    label = re.sub(r"[^\w\-]", "_", p.get("label") or "").lower()
    target = f"/mnt/{l}" if l else f"/mnt/{label or 'windows'}"
    fs = FS_TYPES[p["fstype"]]
    writable = re.search(r"\b(write|writable|read.?write|edit|modify|rw)\b", text, re.I)
    opts = "uid=$(id -u),gid=$(id -g)" if writable else "ro"
    cmd = f"sudo mkdir -p {target} && sudo mount -t {fs} -o {opts} {p['path']} {target} && ls {target}"
    note = f"Mounting {p['path']} ({_gb(p)} {p['fstype']}{', ' + p['label'] if p.get('label') else ''}) at {target}"
    note += ", read-write." if writable else ", read-only (say 'writable' to allow changes)."
    if len(parts) > 1:
        others = ", ".join(f"{d['path']} ({_gb(d)})" for d in parts[1:3])
        note += f" Other unmounted drives: {others}; edit the device if this isn't the one."
    if writable and p["fstype"] == "ntfs":
        note += " If Windows uses Fast Startup, turn it off first or the mount may fail."
    return cmd, note


def unmount_command(text):
    l = letter(text)
    return f"sudo umount /mnt/{l}" if l else None
