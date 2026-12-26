"""Tier-1 runtime: tiny int8 linear classifier, pure Python (no numpy needed).

File format (model.bin):
  b"CMD1" | uint32 dim | uint32 n_classes | uint32 len(json) | json class names
  | float32[n] scales | float32[n] bias | int8[dim * n] weights (row = feature bucket)
"""
import array
import json
import math
import os
import struct

from .features import featurize

_PATH = os.path.join(os.path.dirname(__file__), "model.bin")
_model = None


def load(path=_PATH):
    global _model
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"CMD1":
        raise ValueError("not a cmd. model file")
    dim, n, jl = struct.unpack_from("<III", data, 4)
    off = 16
    classes = json.loads(data[off:off + jl]); off += jl
    scales = array.array("f"); scales.frombytes(data[off:off + 4 * n]); off += 4 * n
    bias = array.array("f"); bias.frombytes(data[off:off + 4 * n]); off += 4 * n
    w = array.array("b"); w.frombytes(data[off:off + dim * n])
    _model = (dim, n, classes, scales, bias, w)
    return _model


def predict(text: str):
    """Return [(intent, probability), ...] sorted best first."""
    dim, n, classes, scales, bias, w = _model or load()
    logits = list(bias)
    for bucket, val in featurize(text).items():
        row = bucket * n
        for c in range(n):
            logits[c] += w[row + c] * scales[c] * val
    m = max(logits)
    exps = [math.exp(x - m) for x in logits]
    s = sum(exps)
    return sorted(((classes[i], exps[i] / s) for i in range(n)), key=lambda x: -x[1])
