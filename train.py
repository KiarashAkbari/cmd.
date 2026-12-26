#!/usr/bin/env python3
"""Train the tier-1 model. Dev-time only (needs numpy); users never run this.

    pip install numpy        # or: sudo apt install python3-numpy
    python3 train.py         # writes nlcmd/model.bin, prints accuracy
"""
import json
import os
import random
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nlcmd.features import DIM, featurize  # noqa: E402
from nlcmd.intents import INTENTS, NONE_PHRASES  # noqa: E402

SEED = 7
PER_INTENT = 400
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nlcmd", "model.bin")

FILL = {
    "pkg": "firefox git curl vlc vim htop gimp python3 nodejs docker.io steam chromium-browser "
           "wget zip unzip ffmpeg neofetch tmux openssh-server nginx code obs-studio".split(),
    "file": "file.txt notes.md report.pdf photo.jpg script.sh main.py data.csv todo.txt "
            "config.yaml backup.tar.gz video.mp4 resume.docx index.html app.log song.mp3".split(),
    "archive": "backup.tar.gz files.zip photos.zip project.tar archive.7z logs.tar.xz data.rar".split(),
    "place": "home downloads documents desktop pictures /var/log /etc ~/projects here "
             "this folder the system /tmp music videos".split(" "),
    "letter": list("cdefgh"),
    "word": "error password todo TODO main config hello import warning".split(),
    "proc": "firefox chrome python node java vlc spotify code steam zoom".split(),
    "svc": "nginx apache2 ssh docker mysql postgresql bluetooth cups network-manager cron".split(),
    "host": "google.com 8.8.8.8 github.com 1.1.1.1 example.org ubuntu.com".split(),
    "url": ["https://example.com/file.zip", "https://github.com/user/repo/archive/main.zip",
            "http://site.org/image.iso", "https://cdn.test.io/setup.deb"],
    "num": ["80", "443", "8080", "3000", "1234", "5432", "22", "9876"],
    "name": "projects photos work backup test new_folder src".split(),
}
FILL["place"] = [p for p in FILL["place"] if p]
from nlcmd.everyday import EXTRA_FILL  # noqa: E402
FILL.update(EXTRA_FILL)
FILL["name"] += ["HomeWifi", "Starbucks", "TP-Link_5G", "office"]
PREFIX = ["", "", "", "please ", "can you ", "hey ", "how do i ", "i want to ", "could you ", "cmd "]
SUFFIX = ["", "", "", " please", " for me", " now", "?"]


def fill(phrase, rng):
    out = phrase
    while "{" in out:
        s, e = out.index("{"), out.index("}")
        out = out[:s] + rng.choice(FILL[out[s + 1:e]]) + out[e + 1:]
    return out


def typo(text, rng):
    words = text.split()
    i = rng.randrange(len(words))
    w = words[i]
    if len(w) > 3 and "." not in w and "/" not in w:
        j = rng.randrange(len(w) - 1)
        w = w[:j] + w[j + 1] + w[j] + w[j + 2:] if rng.random() < 0.5 else w[:j] + w[j + 1:]
        words[i] = w
    return " ".join(words)


def augment(text, rng):
    t = rng.choice(PREFIX) + text + rng.choice(SUFFIX)
    if rng.random() < 0.15:
        t = typo(t, rng)
    if rng.random() < 0.2:
        t = t.capitalize()
    return t


def make_data(rng):
    classes = sorted(INTENTS) + ["none"]
    X, y = [], []
    for ci, c in enumerate(classes):
        phrases = NONE_PHRASES if c == "none" else INTENTS[c][1]
        for _ in range(PER_INTENT):
            X.append(augment(fill(rng.choice(phrases), rng), rng))
            y.append(ci)
    return classes, X, y


def to_csr(texts):
    """Sparse rows as flat arrays (indptr, indices, values): no scipy needed."""
    indptr, indices, values = [0], [], []
    for t in texts:
        f = featurize(t)
        indices.extend(f.keys()); values.extend(f.values()); indptr.append(len(indices))
    return np.array(indptr), np.array(indices, np.int64), np.array(values, np.float32)


def _batch(csr, rows):
    indptr, indices, values = csr
    starts, ends = indptr[rows], indptr[rows + 1]
    lens = ends - starts
    flat = np.concatenate([np.arange(s, e) for s, e in zip(starts, ends)])
    rowid = np.repeat(np.arange(len(rows)), lens)
    return indices[flat], values[flat], rowid


def train(csr, y, n_classes, epochs=25, lr=20.0, l2=1e-7, batch=128, seed=SEED):
    rs = np.random.RandomState(seed)
    W = np.zeros((DIM, n_classes), np.float32)
    b = np.zeros(n_classes, np.float32)
    y = np.asarray(y)
    idx = np.arange(len(y))
    for ep in range(epochs):
        rs.shuffle(idx)
        for s in range(0, len(idx), batch):
            bi = idx[s:s + batch]
            cols, vals, rowid = _batch(csr, bi)
            logits = np.zeros((len(bi), n_classes), np.float32)
            np.add.at(logits, rowid, W[cols] * vals[:, None])
            logits += b
            logits -= logits.max(1, keepdims=True)
            p = np.exp(logits); p /= p.sum(1, keepdims=True)
            p[np.arange(len(bi)), y[bi]] -= 1
            p /= len(bi)
            gW = np.zeros_like(W)
            np.add.at(gW, cols, vals[:, None] * p[rowid])
            W -= lr * (gW + l2 * W)
            b -= lr * p.sum(0)
        lr *= 0.92
    return W, b


def save(W, b, classes, path=OUT):
    scales = np.abs(W).max(0) / 127.0
    scales[scales == 0] = 1.0
    Wq = np.clip(np.round(W / scales), -127, 127).astype(np.int8)
    js = json.dumps(classes).encode()
    with open(path, "wb") as f:
        f.write(b"CMD1" + struct.pack("<III", DIM, len(classes), len(js)) + js)
        f.write(scales.astype("<f4").tobytes())
        f.write(b.astype("<f4").tobytes())
        f.write(Wq.tobytes())  # row-major: [bucket][class]
    return os.path.getsize(path)


def main():
    rng = random.Random(SEED)
    classes, X, y = make_data(rng)
    order = list(range(len(X)))
    rng.shuffle(order)
    cut = int(len(order) * 0.9)
    tr, te = order[:cut], order[cut:]
    csr = to_csr([X[i] for i in tr])
    W, b = train(csr, [y[i] for i in tr], len(classes))
    size = save(W, b, classes)

    from nlcmd import model
    model.load(OUT)
    correct = sum(model.predict(X[i])[0][0] == classes[y[i]] for i in te)
    print(f"classes: {len(classes)}  train: {len(tr)}  model: {size / 1024:.0f} KB")
    print(f"held-out accuracy (generated): {correct / len(te):.1%}")
    print("run real-world eval:  python3 -m unittest discover -s tests -t . -v")


if __name__ == "__main__":
    main()
