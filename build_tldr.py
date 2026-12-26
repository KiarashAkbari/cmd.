#!/usr/bin/env python3
"""Build the tier-2 offline index from tldr-pages (dev-time only).

    python3 build_tldr.py            # downloads tldr-pages, writes nlcmd/tldr.idx.gz

tldr-pages content is CC BY 4.0, (c) the tldr-pages team and contributors:
https://github.com/tldr-pages/tldr
"""
import gzip
import io
import json
import os
import re
import sys
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nlcmd.lookup import tokens  # noqa: E402

URL = "https://github.com/tldr-pages/tldr/releases/download/v2.3/tldr-pages.en.zip"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nlcmd", "tldr.idx.gz")
PLATFORMS = ("common", "linux")


def parse(name, text):
    summary = " ".join(l[1:].strip() for l in text.splitlines()
                       if l.startswith(">") and "More information" not in l and "tldr " not in l)
    out = []
    for desc, cmd in re.findall(r"^- (.+?):?\s*\n\s*\n`(.+)`\s*$", text, re.M):
        desc = re.sub(r"\[(\w+)\]", r"\1", desc)  # "[c]reate" -> "create"
        desc = re.sub(r"`", "", desc)
        out.append((name, desc.strip(), cmd.strip(), summary))
    return out


def main():
    print("downloading", URL)
    data = urllib.request.urlopen(URL).read()
    z = zipfile.ZipFile(io.BytesIO(data))
    seen, entries = set(), []
    for platform in PLATFORMS:  # linux pages override common ones with the same name
        for n in sorted(z.namelist()):
            if n.startswith(platform + "/") and n.endswith(".md"):
                name = n.split("/")[-1][:-3]
                if platform == "common" and f"linux/{name}.md" in z.namelist():
                    continue
                if name in seen:
                    continue
                seen.add(name)
                entries.extend(parse(name, z.read(n).decode("utf-8", "replace")))

    # postings: token -> [entry ids]; doc tokens = name + description (+ page summary, weaker)
    postings, lengths = {}, []
    for i, (name, desc, cmd, summary) in enumerate(entries):
        cmd_toks = [e.lower() for e in re.findall(r"\.([A-Za-z0-9]{2,5})\b", cmd)]  # file types: gif, mp4, pdf
        toks = tokens(name.replace("-", " ")) + [name] + tokens(desc) * 2 + tokens(summary) + cmd_toks
        lengths.append(len(toks))
        tf = {}
        for t in toks:
            tf[t] = tf.get(t, 0) + 1
        for t, c in tf.items():
            postings.setdefault(t, []).append([i, c])
    blob = {"v": 1, "source": URL, "license": "CC BY 4.0, tldr-pages team and contributors",
            "entries": [[n, d, c] for n, d, c, _ in entries], "len": lengths, "post": postings,
            "pages": {n: sm for n, _, _, sm in entries}}
    with gzip.open(OUT, "wt", encoding="utf-8", compresslevel=9) as f:
        json.dump(blob, f, separators=(",", ":"))
    print(f"pages: {len(seen)}  examples: {len(entries)}  index: {os.path.getsize(OUT) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
