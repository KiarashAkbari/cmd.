"""Text -> sparse hashed features. Shared by training and runtime, pure Python."""
import re
import zlib

DIM = 1 << 14  # 16384 hashed buckets

_URL = re.compile(r"https?://\S+")
_FILE = re.compile(r"(?<![\w/])(?:[~./\w\-]*/)?[\w\-]+\.[A-Za-z0-9]{1,8}(?:\.[A-Za-z0-9]{1,4})?(?!\w)")
_PATH = re.compile(r"(?<!\w)(?:~|/)[\w./\-]*")
_NUM = re.compile(r"\b\d+\b")
_QUOTE = re.compile(r"\"[^\"]*\"|'[^']*'")


_CONTRACTIONS = [(r"\b(\w+)'s\b", r"\1 is"), (r"n't\b", " not"), (r"'re\b", " are"),
                 (r"'m\b", " am"), (r"'ll\b", " will"), (r"'ve\b", " have"), (r"'d\b", " would")]


def normalize(text: str) -> str:
    t = text.lower().replace("\u2019", "'")
    for pat, rep in _CONTRACTIONS:
        t = re.sub(pat, rep, t)
    t = _QUOTE.sub(" qtext ", t)
    t = _URL.sub(" urlx ", t)
    t = _FILE.sub(" filex ", t)
    t = _PATH.sub(" pathx ", t)
    t = _NUM.sub(" numx ", t)
    t = re.sub(r"[^a-z' ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _h(s: str) -> int:
    return zlib.crc32(s.encode()) % DIM


def featurize(text: str):
    """Return {bucket: weight} with word 1-2 grams and char 3-5 grams."""
    words = normalize(text).split()
    feats = {}

    def add(key, w=1.0):
        b = _h(key)
        feats[b] = feats.get(b, 0.0) + w

    for i, w in enumerate(words):
        add("w:" + w, 1.0)
        if i:
            add("b:" + words[i - 1] + "_" + w, 1.0)
        padded = f"<{w}>"
        for n in (3, 4, 5):
            for j in range(len(padded) - n + 1):
                add("c:" + padded[j:j + n], 0.3)
    norm = sum(v * v for v in feats.values()) ** 0.5 or 1.0
    return {k: v / norm for k, v in feats.items()}
