"""Everyday built-ins for beginners: problems, not commands ("my disk is full", "wifi off").

Merged into INTENTS by intents.py. Same shape: name -> (build(text), training phrases).
"""
import re
import shutil

from . import slots as S

_STOPWORDS = set("""what was that the a an i my me command commands ran run used typed type
history search find show in on from yesterday today earlier last week ago one thing for with
did do does please can you s its it's what's that's""".split())


def _fixed(cmd):
    return lambda t: cmd


def _direction(t, choices):
    low = t.lower()
    for word in choices:
        if re.search(rf"\b{word}\b", low):
            return word
    return None


def _minutes(t):
    m = re.search(r"(\d+)\s*(h|hr|hrs|hour|hours|m|min|mins|minute|minutes)\b", t, re.I)
    if not m:
        return 60 if re.search(r"\b(an|one) hour\b", t, re.I) else None
    n = int(m.group(1))
    return n * 60 if m.group(2).lower().startswith("h") else n


# --- builders ---------------------------------------------------------------

def _wifi_connect(t):
    q = S.quoted(t)
    m = re.search(r"\b(?:to|network)\s+(?:the\s+)?(?:wifi\s+|network\s+)?(?:called\s+|named\s+)?(.+?)\s*$", t, re.I)
    ssid = q[0] if q else (m.group(1) if m else None)
    if not ssid or ssid.lower() in ("wifi", "the wifi", "internet", "network"):
        return "nmcli device wifi list"
    return f"nmcli --ask device wifi connect {S.q(ssid)}"


def _wifi_toggle(t):
    d = _direction(t, ("off", "disable", "on", "enable"))
    state = "off" if d in ("off", "disable") else "on"
    return f"nmcli radio wifi {state}"


def _bluetooth(t):
    d = _direction(t, ("off", "disable", "on", "enable"))
    return "rfkill block bluetooth" if d in ("off", "disable") else "rfkill unblock bluetooth"


def _volume(t):
    low = t.lower()
    if re.search(r"\b(unmute|un-mute|sound back)\b", low):
        return "pactl set-sink-mute @DEFAULT_SINK@ 0"
    if re.search(r"\b(mute|silence|quiet)\b", low):
        return "pactl set-sink-mute @DEFAULT_SINK@ toggle"
    n = S.number(t)
    if n and (re.search(r"\b(to|at|set)\b", low) or not re.search(
            r"\b(up|down|by|more|less|lower|raise|increase|decrease|reduce|louder|quieter)\b", low)):
        return f"pactl set-sink-volume @DEFAULT_SINK@ {min(int(n), 150)}%"
    step = f"{n or 10}%"
    if re.search(r"\b(down|lower|decrease|reduce|less|quieter)\b", low):
        return f"pactl set-sink-volume @DEFAULT_SINK@ -{step}"
    return f"pactl set-sink-volume @DEFAULT_SINK@ +{step}"


def _brightness(t):
    low = t.lower()
    n = S.number(t)
    if n and (re.search(r"\b(to|at|set)\b", low) or not re.search(
            r"\b(up|down|by|more|less|lower|raise|increase|decrease|reduce|brighter|dimmer|dim)\b", low)):
        return f"brightnessctl set {min(int(n), 100)}%"
    step = f"{n or 10}%"
    if re.search(r"\b(down|lower|decrease|reduce|dim\w*|dark\w*|less)\b", low):
        return f"brightnessctl set {step}-"
    return f"brightnessctl set +{step}"


def _screenshot(t):
    low = t.lower()
    flag = "-a " if re.search(r"\b(area|part|region|select)\b", low) else "-w " if "window" in low else ""
    return f"gnome-screenshot {flag}-f ~/Pictures/screenshot-$(date +%F-%H%M%S).png"


def _temperature(t):
    if shutil.which("sensors"):
        return "sensors"
    return ("paste <(cat /sys/class/thermal/thermal_zone*/type) <(cat /sys/class/thermal/thermal_zone*/temp)"
            " | awk '{printf \"%-20s %.1f C\\n\", $1, $2/1000}'")


def _site_down(t):
    h = S.url(t) or S.host(t)
    if not h:   # 'is google down' -> google.com
        m = re.search(r"\b(?:is|open|reach|load|check(?: if)?)\s+([a-z0-9][a-z0-9\-]{1,30})\s+"
                      r"(?:down|up|working|online|offline|broken|dead)\b", t.lower())
        if not m or m.group(1) in ("it", "the", "my", "this", "internet", "wifi", "site", "website", "server"):
            return None
        h = m.group(1) + ".com"
    u = h if h.startswith("http") else f"https://{h}"
    return f"curl -sS -o /dev/null -m 10 -w '%{{http_code}} in %{{time_total}}s\\n' {S.q(u)}"


def _recent(t):
    low = t.lower()
    where = "~/Downloads" if "download" in low else (S.known_place(t) or "~")
    if "hour" in low:
        age = "-mmin -60"
    elif "week" in low:
        age = "-mtime -7"
    elif "yesterday" in low:
        age = "-mtime -2"
    else:
        age = '-newermt "$(date +%F)"'
    depth = "-maxdepth 1 " if where == "~/Downloads" else ""
    return (f"find {where} {depth}-type f {age} -not -path '*/.*' -printf '%TY-%Tm-%Td %TH:%TM  %p\\n'"
            " 2>/dev/null | sort | tail -n 30")


def _install_deb(t):
    f = [x for x in S.files(t) if x.lower().endswith(".deb")]
    if not f:
        return None
    p = f[0] if f[0].startswith(("/", "~", "./")) else "./" + f[0]
    return f"sudo apt install {S.q(p)}"


def _history(t):
    q = S.quoted(t)
    if q:
        term = q[0]
    else:
        words = [w for w in re.findall(r"[\w.\-]+", t.lower().replace("'", "")) if w not in _STOPWORDS
                 and w not in ("whats", "thats")]
        if not words:
            return None
        term = words[0]
    return f"fc -l 1 | grep -i -- {S.q(term)} | tail -n 20"


def _fix_perms(t):
    p = S.files(t) or [S.path_after_prep(t, None) or ""]
    p = p[0] or "."
    return f"sudo chown -R $USER:$USER {S.q(p)}"


def _share(t):
    where = S.path_after_prep(t, ".")
    return f"python3 -m http.server 8000 --directory {S.q(where)}"


def _add_user(t):
    m = re.search(r"\b(?:named|called|user)\s+([a-z_][a-z0-9_\-]{0,31})\s*$", t, re.I)
    return f"sudo adduser {m.group(1).lower()}" if m and m.group(1).lower() not in ("account",) else "sudo adduser {{username}}"


def _shutdown_later(t):
    m = _minutes(t)
    return f"sudo shutdown +{m}" if m else None


_VERSION_ALIASES = {"python": "python3", "pip": "pip3", "node": "node", "nodejs": "node", "java": "java",
                    "kernel": "uname -r", "linux kernel": "uname -r", "ubuntu": "lsb_release -d"}


def _version(t):
    words = [w for w in re.findall(r"[\w.+\-]+", t.lower())
             if w not in _STOPWORDS | {"version", "which", "is", "of", "installed", "have", "got", "check"}]
    if not words:
        return None
    w = words[0]
    alias = _VERSION_ALIASES.get(w, w)
    if " " in alias:
        return alias
    if not re.fullmatch(r"[\w.+\-]+", alias):
        return None
    return f"{alias} --version 2>/dev/null || echo '{alias} is not installed'"


INTENTS_EXTRA = {
    "free_space": (_fixed("sudo apt autoremove && sudo apt clean && sudo journalctl --vacuum-time=7d"), [
        "free up space", "my disk is full", "clean up my system", "clear cache", "delete junk files",
        "make some room on my drive", "clean apt cache", "remove old packages", "i'm out of disk space",
        "clean my computer", "my hard drive is full", "running out of space", "low disk space warning",
        "storage is almost full", "no space left on device"]),
    "why_slow": (_fixed(
        "ps -eo comm=,pcpu=,rss= | awk '{c[$1]+=$2; m[$1]+=$3} END {for (p in c) "
        "printf \"%-18s %6.1f%% CPU %7.0f MB\\n\", p, c[p], m[p]/1024}' | sort -k2 -rn | head -n 8; "
        "echo; free -h | head -n 3; df -h / | tail -n 1"), [
        "why is my computer slow", "my laptop is slow", "what is slowing down my pc", "system is lagging",
        "why is everything so slow", "computer is freezing", "pc is laggy", "check why it's slow"]),
    "fix_broken": (_fixed("sudo dpkg --configure -a && sudo apt --fix-broken install"), [
        "fix broken packages", "apt is broken", "fix my installs", "an install failed fix it",
        "repair apt", "dpkg was interrupted", "fix broken dependencies", "unmet dependencies"]),
    "apt_lock": (_fixed("sudo lsof /var/lib/dpkg/lock-frontend /var/lib/apt/lists/lock 2>/dev/null; "
                        "ps aux | grep -E '[a]pt|[d]pkg|[u]nattended'"), [
        "apt is locked", "could not get lock", "dpkg lock error", "another process is using apt",
        "unable to acquire the dpkg frontend lock", "what is holding the apt lock"]),
    "restart_wifi": (_fixed("sudo systemctl restart NetworkManager"), [
        "wifi is not working", "restart wifi", "fix my internet", "restart network", "reset the network",
        "internet stopped working", "reconnect wifi", "my wifi keeps dropping"]),
    "restart_sound": (_fixed("systemctl --user restart pipewire pipewire-pulse wireplumber"), [
        "no sound", "sound is not working", "restart audio", "fix my sound", "audio stopped working",
        "speakers not working", "restart the sound system"]),
    "wifi_list": (_fixed("nmcli device wifi list"), [
        "show wifi networks", "what wifi is around", "list wireless networks", "scan for wifi",
        "available wifi networks", "which networks can i join"]),
    "wifi_connect": (_wifi_connect, [
        "connect to wifi {name}", "join the network {name}", "connect to {name} wifi",
        "connect to the wifi called {name}", "join wifi \"{name}\"", "connect me to {name}"]),
    "wifi_password": (_fixed("nmcli device wifi show-password"), [
        "show wifi password", "what is my wifi password", "show the password of this network",
        "i forgot the wifi password", "share wifi password", "wifi qr code"]),
    "wifi_toggle": (_wifi_toggle, [
        "turn off wifi", "turn on wifi", "disable wifi", "enable wifi", "wifi off", "wifi on",
        "switch wifi off", "switch on the wifi"]),
    "bluetooth": (_bluetooth, [
        "turn on bluetooth", "turn off bluetooth", "enable bluetooth", "disable bluetooth",
        "bluetooth on", "bluetooth off", "switch bluetooth off"]),
    "volume": (_volume, [
        "volume up", "volume down", "turn up the volume", "make it louder", "make it quieter",
        "mute", "unmute", "mute the sound", "set volume to {num}", "lower the volume", "louder",
        "volume {num}", "volume {num} percent", "sound {num}%"]),
    "brightness": (_brightness, [
        "brightness up", "brightness down", "make the screen brighter", "dim the screen",
        "set brightness to {num}", "lower screen brightness", "screen too bright", "screen too dark",
        "brightness {num}", "brightness {num} percent", "screen brightness {num}%"]),
    "screenshot": (_screenshot, [
        "take a screenshot", "screenshot", "capture the screen", "screenshot of an area",
        "take a screenshot of this window", "save a screenshot", "print screen"]),
    "battery": (_fixed("upower -i $(upower -e | grep -m1 BAT) | grep -E 'state|percentage|time to|capacity'"), [
        "battery level", "how much battery do i have", "battery health", "is my laptop charging",
        "battery status", "how long will my battery last", "battery percentage"]),
    "temperature": (_temperature, [
        "cpu temperature", "how hot is my laptop", "check temperature", "is my pc overheating",
        "show temps", "laptop is getting hot"]),
    "online_check": (_fixed("ping -c 2 -W 2 1.1.1.1 >/dev/null && echo Online || echo Offline"), [
        "am i online", "is my internet working", "check internet connection", "do i have internet",
        "test my connection", "am i connected to the internet"]),
    "public_ip": (_fixed("curl -s https://ifconfig.me; echo"), [
        "what is my public ip", "my external ip", "show my internet ip", "public ip address",
        "what ip do websites see"]),
    "site_down": (_site_down, [
        "is {host} down", "is {host} working", "check if {host} is up", "is the site {host} online",
        "why can't i open {host}", "test {url}", "is google down", "is youtube down", "is github working",
        "is instagram down for everyone", "is twitter down right now", "is chatgpt down", "is reddit up",
        "is gmail working", "is discord down"]),
    "recent_files": (_recent, [
        "what did i download today", "recent downloads", "files i downloaded this week",
        "show recently changed files", "what files changed in the last hour", "newest files in {place}",
        "files modified yesterday", "latest downloads"]),
    "empty_trash": (_fixed("gio trash --empty"), [
        "empty the trash", "empty trash", "clear the recycle bin", "delete everything in trash",
        "clean the trash can"]),
    "install_deb": (_install_deb, [
        "install {deb}", "install this deb file {deb}", "how do i install {deb}", "open {deb} and install it",
        "setup {deb}"]),
    "history_search": (_history, [
        "what was that {pkg} command i ran", "search my history for {pkg}", "find the {pkg} command i used",
        "which {pkg} command did i run yesterday", "show my command history for {pkg}",
        "what did i type for {pkg}"]),
    "fix_permissions": (_fix_perms, [
        "permission denied on {file}", "i can't edit {file}", "fix permissions of {place}",
        "make {file} mine", "take ownership of {place}", "access denied to {file}"]),
    "share_folder": (_share, [
        "share this folder with my phone", "share files on my network", "send files to my phone over wifi",
        "start a file server here", "share {place} on the local network", "serve this folder"]),
    "keep_awake": (_fixed('systemd-inhibit --what=idle:sleep --why="cmd. keep awake" sleep infinity'), [
        "keep my laptop awake", "don't let it sleep", "prevent sleep", "stay awake",
        "stop the screen from turning off", "keep the computer on"]),
    "shutdown_later": (_shutdown_later, [
        "shut down in {num} minutes", "turn off the computer in 1 hour", "shutdown after {num} min",
        "power off in 2 hours", "schedule shutdown in {num} minutes"]),
    "change_password": (_fixed("passwd"), [
        "change my password", "reset my login password", "set a new password", "update my user password",
        "i want a new password", "change the password for my account"]),
    "add_user": (_add_user, [
        "add a new user", "create a user named {name}", "make a new account for {name}", "add user {name}",
        "create another user account", "new user called {name}"]),
    "ssh_keygen": (_fixed('ssh-keygen -t ed25519 -C "$USER@$(hostname)"'), [
        "generate ssh key", "create an ssh key", "make a new ssh key for github", "i need an ssh key",
        "set up ssh keys", "new ssh keypair"]),
    "app_version": (_version, [
        "which version of {pkg} do i have", "{pkg} version", "is {pkg} installed", "check {pkg} version",
        "what python version", "what kernel version"]),
}

# training fillers specific to these intents
EXTRA_FILL = {
    "deb": ["chrome.deb", "google-chrome-stable_current_amd64.deb", "discord.deb", "zoom_amd64.deb",
            "~/Downloads/app.deb"],
}

# which apt package provides a tool, for "isn't installed" hints
PACKAGE_OF = {"brightnessctl": "brightnessctl", "gnome-screenshot": "gnome-screenshot", "sensors": "lm-sensors",
              "nmcli": "network-manager", "pactl": "pulseaudio-utils", "upower": "upower", "rfkill": "util-linux",
              "gio": "libglib2.0-bin", "curl": "curl", "lsof": "lsof", "fc": None}


def slow_hints():
    """Plain-English reasons, read live from /proc, e.g. 'Swap is 97% full: you're out of RAM.'"""
    hints = []
    try:
        info = {}
        for line in open("/proc/meminfo"):
            k, v = line.split(":")
            info[k] = int(v.split()[0])
        avail = info["MemAvailable"] / info["MemTotal"]
        swap = 1 - info["SwapFree"] / info["SwapTotal"] if info.get("SwapTotal") else 0
        if avail < 0.15 or swap > 0.8:
            hints.append(f"RAM is the problem: {avail:.0%} free, swap {swap:.0%} full. Close apps or browser tabs you don't need.")
        load = float(open("/proc/loadavg").read().split()[0])
        import os
        if load > (os.cpu_count() or 1) * 1.5:
            hints.append(f"The CPU is overloaded (load {load:.1f} on {os.cpu_count()} cores).")
        st = os.statvfs("/")
        free = st.f_bavail / st.f_blocks
        if free < 0.1:
            hints.append(f"Your disk is {1 - free:.0%} full. Try:  cmd free up space")
    except (OSError, KeyError, ValueError, ZeroDivisionError):
        pass
    return " ".join(hints) or "Nothing obvious: RAM, CPU and disk look OK. The top apps are listed first."
