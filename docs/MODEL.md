# Model & data

cmd. answers most everyday requests with a model small enough to read in an afternoon.

## Tier 1: the classifier

| | |
|---|---|
| Type | linear classifier (softmax), int8 weights with one float scale per class |
| Classes | 75 built-in tasks + `none` (out of scope) |
| Features | 16,384 hashed buckets: word 1–2 grams + character 3–5 grams |
| File | `nlcmd/model.bin`, about 1.2 MB |
| Runtime | pure Python (`array`, `struct`), no numpy |
| Held-out accuracy | 99.4% on generated phrasings (optimistic: same generator as training) |

### Features (`features.py`)
Before hashing, the sentence is normalised so the model learns *shapes*, not specifics:

| Input | Becomes |
|---|---|
| `what's` | `what is` (contractions expanded) |
| `"quoted text"` | `qtext` |
| `https://…` | `urlx` |
| `notes.txt`, `./a/b.tar.gz` | `filex` |
| `~/Downloads`, `/etc` | `pathx` |
| `50` | `numx` |

Then word unigrams and bigrams plus character 3–5 grams are hashed with CRC32 into 16,384 buckets.

### File format (`model.bin`)
```
b"CMD1" | uint32 dim | uint32 n_classes | uint32 len(json) | json class names
        | float32[n] scales | float32[n] bias | int8[dim × n] weights
```

### Training (`train.py`, dev-time only)
```bash
sudo apt install python3-numpy
python3 train.py          # writes nlcmd/model.bin and prints accuracy
```
Each task in `intents.py` has template phrases with slots (`{pkg}`, `{file}`, `{path}`, …). `train.py` fills them with random values (400 samples per task, fixed seed 7), adds `NONE_PHRASES` as the out-of-scope class, trains, quantises to int8 and writes the file.

## Tier 2: the tldr index

| | |
|---|---|
| Source | [tldr-pages](https://github.com/tldr-pages/tldr), Linux + common pages, CC BY 4.0 |
| Size | 31,220 examples from 6,957 pages, `nlcmd/tldr.idx.gz` about 2.1 MB |
| Ranking | BM25 over stemmed description + command tokens, popular tools boosted |
| Thresholds | score ≥ 6.0 and ≥ 50% of the request's words covered |

Rebuild it with `python3 build_tldr.py` (downloads the latest tldr-pages).

## Slots (`slots.py`)

Builders pull values out of the sentence with small regex helpers: package names, files, folders after a preposition ("in downloads" → `~/Downloads`), numbers, minutes, URLs, and friendly folder names (`photos` → `~/Pictures`, `desktop`, `documents`, …).

## Evaluation

```bash
python3 -m unittest tests.test_eval -v
```
prints real-world accuracy (hand-written phrasings), everyday accuracy and tier-2 hit rate. These sets are small and were used while tuning, so treat the numbers as a regression check, not a benchmark. `cmd --misses` on a real machine is the honest measure.
