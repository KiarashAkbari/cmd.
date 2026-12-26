"""Tier 2: offline lookup in tldr-pages examples (BM25 ranking, pure Python).

Covers thousands of tools the tiny model doesn't know. The best example is adapted
with any file/folder/URL from the request; leftover {{placeholders}} are left for
the user to fill in on the editable line.
"""
import gzip
import json
import math
import os
import re

_PATH = os.path.join(os.path.dirname(__file__), "tldr.idx.gz")
_idx = None

_STOP = set("""a an the to of in on for and or with from by into at is are be it its this that
how do does i me my you your can could would please want need show what which using use
make get some all any via as about cmd want""".split())

MIN_SCORE = 6.0      # below this, the match is too weak to suggest
MIN_COVERAGE = 0.5   # share of the request's words that must appear in the match


def _stem(w):
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def tokens(text):
    words = re.findall(r"[a-z0-9][a-z0-9+\-]*", text.lower())
    return [_stem(w) for w in words if w not in _STOP and len(w) > 1]


def _load():
    global _idx
    if _idx is None:
        if not os.path.exists(_PATH):
            _idx = False
        else:
            with gzip.open(_PATH, "rt", encoding="utf-8") as f:
                _idx = json.load(f)
            _idx["avg"] = sum(_idx["len"]) / len(_idx["len"])
    return _idx


# Well-known tools get a boost over obscure ones that happen to share words.
POPULAR = set("""apt dpkg snap flatpak git ssh scp rsync curl wget tar zip unzip gzip 7z ffmpeg convert magick
mogrify identify gs pdftk qpdf pdftotext lsblk blkid mount umount df du free top htop ps kill pkill
systemctl journalctl ip ss ping traceroute dig nslookup nmcli iwconfig ufw iptables lsusb lspci lscpu
uname hostnamectl timedatectl chmod chown ln find grep sed awk sort uniq wc head tail less cat diff
cp mv rm mkdir touch xargs crontab watch tmux screen docker python pip venv node npm make gcc
useradd usermod passwd sudo su who w last history alias man nano vim zip uptime dmesg lshw sensors
acpi upower xrandr pactl amixer scrot gnome-screenshot xdg-open fdisk parted mkfs dd shred
openssl gpg base64 sha256sum md5sum jq yt-dlp youtube-dl rename tree ncdu nmap netstat
nvidia-smi inxi neofetch lsof fuser killall service reboot shutdown hostname whoami id""".split())


def _installed(name):
    import shutil
    return shutil.which(name) is not None


def search(text, k=3):
    """Return [(score, coverage, name, description, command)] best first."""
    idx = _load()
    if not idx:
        return []
    q = list(dict.fromkeys(tokens(text)))
    if not q:
        return []
    N, avg, lens, post = len(idx["entries"]), idx["avg"], idx["len"], idx["post"]
    scores, hits = {}, {}
    for t in q:
        plist = post.get(t)
        if not plist:
            continue
        idf = math.log(1 + (N - len(plist) + 0.5) / (len(plist) + 0.5))
        for doc, tf in plist:
            s = idf * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * lens[doc] / avg))
            scores[doc] = scores.get(doc, 0.0) + s
            hits[doc] = hits.get(doc, 0) + 1
    words = set(re.findall(r"[a-z0-9][a-z0-9+\-]*", text.lower()))
    ranked = []
    for d in sorted(scores, key=lambda d: -scores[d])[:60]:
        name, desc, cmd = idx["entries"][d]
        if cmd.startswith("tldr ") or desc.lower().startswith("view documentation"):
            continue                      # alias pages that only point to other docs
        s = scores[d]
        cov = hits[d] / len(q)
        s *= 0.4 + cov                    # prefer matches covering more of the request
        if name in words and cov >= 0.5:
            s *= 1.3                      # user named the tool
        if name in POPULAR:
            s *= 1.6
        if _installed(name.split("-")[0]):
            s *= 1.4                      # already on this machine
        cmd_words = set(re.findall(r"[a-z0-9]+", cmd.lower()))
        s *= 1 + 0.25 * len(words & cmd_words - _STOP)   # "gif" appears in the command itself
        if re.match(r"(display|show) (the )?(help|version)", desc.lower()):
            s *= 0.3
        ranked.append((s, cov, name, desc, cmd))
    ranked.sort(key=lambda r: -r[0])
    return ranked[:k]


_OPT = re.compile(r"\{\{\[([^|\]]+)\|[^\]]*\]\}\}")   # {{[-C|--directory]}} -> -C
_PH = re.compile(r"\{\{(.*?)\}\}")
_PH_EXT = re.compile(r"\{\{(.*?)\}\}(\.[A-Za-z0-9]+)?")


def adapt(command, files=(), paths=(), urls=()):
    """Fill tldr placeholders with values from the request where it's obvious."""
    cmd = _OPT.sub(r"\1", command)
    files, paths, urls = list(files), list(paths), list(urls)

    def fill(m):
        ph, ext = m.group(1), m.group(2) or ""
        low = ph.lower()
        if "url" in low and urls:
            return urls.pop(0) + ext
        if ("file" in low or "path/to" in low or "input" in low) and "dir" not in low and files:
            f = files.pop(0)
            return f if (ext and "." in f.split("/")[-1]) else f + ext   # don't double the extension
        if ("dir" in low or "path" in low) and paths:
            return paths.pop(0) + ext
        return m.group(0)

    return _PH_EXT.sub(fill, cmd)


def has_placeholders(cmd):
    return bool(_PH.search(cmd))
