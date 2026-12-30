# Architecture

cmd. is two small pieces: a **shell wrapper** that owns your terminal, and a **Python engine** that turns a sentence into one command. The engine never runs anything. Only the wrapper does, and only after you press Enter.

```
 you type ─► shell wrapper ─► engine ─► one line back ─► editable line ─► Enter ─► safety re-check ─► run
             cmd.zsh / .bash   nlcmd     level·command·…   vared / read -e
```

## Repository

```
cmd./
├── install.sh            installer (from a clone, or curl | bash)
├── shell/
│   ├── cmd.zsh           zsh wrapper: editable line, colors, grey suggestions, completion
│   ├── cmd.bash          bash wrapper: editable line (read -e), completion
│   └── uninstall.sh
├── nlcmd/                the engine (pure Python standard library)
│   ├── __main__.py       entry point, routing between tiers, control words (help, save, key …)
│   ├── ai.py             tier 0: bring-your-own AI model
│   ├── saved.py          your saved commands
│   ├── model.py          tier 1 runtime: int8 linear classifier
│   ├── features.py       text → hashed features (shared with training)
│   ├── model.bin         tier 1 weights (~1.2 MB)
│   ├── intents.py        built-in tasks: training phrases + command builders
│   ├── everyday.py       more built-ins for beginners (Wi-Fi, sound, battery …)
│   ├── slots.py          pulls names, files, folders, numbers, URLs out of a sentence
│   ├── drives.py         finds unmounted Windows / USB partitions
│   ├── lookup.py         tier 2: BM25 search over tldr-pages examples
│   ├── tldr.idx.gz       tier 2 index (~2.1 MB, 31,220 examples from 6,957 pages)
│   ├── safety.py         the safety filter
│   └── misses.py         local log of misses (cmd --misses)
├── train.py              dev-time: trains model.bin (needs numpy)
├── build_tldr.py         dev-time: builds tldr.idx.gz
├── tests/                unittest suite
├── assets/               logo, banners, icon, and the script that draws them
└── docs/
```

## The wrapper ↔ engine contract

The wrapper calls `python3 -m nlcmd <words>` and reads **one line** from stdout, fields separated by `\x1f` (ASCII unit separator):

```
level ␟ command ␟ reason ␟ note ␟ on_empty
```

| Field | Meaning |
|---|---|
| `level` | `safe` · `caution` · `dangerous` · `blocked` · `unknown` · `info` |
| `command` | the suggestion (may contain `{{blanks}}` to fill in) |
| `reason` | why it got that level, or why there's no answer |
| `note` | an extra line to print first: where it came from, a hint, a warning |
| `on_empty` | message to print if the command outputs nothing (for searches) |

Everything meant for your eyes (menus, prompts, help) goes to **stderr**, so it shows in the terminal while stdout stays machine-readable. Interactive prompts (tldr choices, `cmd key add`) read from `/dev/tty`.

Exit codes: `0` answered, `2` not understood, `1` informational flags (`--help`, `--version`, `--explain`).

Hidden flags the wrapper uses: `--check <command>` (re-check after editing), `--save <last command> <words>`, `--log-edit <request> <suggested> <final>`.

## From sentence to command

```
                         ┌─ saved command with these words? ──► use it
request ─► control word? ┤
  (help, save, key …)    ├─ AI key set and on? ──► tier 0: your AI model ──┐ fails? fall through
                         │                                                  ▼
                         └──────────────► tier 1: built-in classifier ─► confident? ──► built-in builder
                                                     │ unsure
                                                     ▼
                                          tier 2: tldr lookup ─► best example, adapted with your files/paths
                                                     │ nothing
                                                     ▼
                                                  unknown
                                                     │
                       every answer ─────────────────┴─► safety.check() ─► wrapper
```

### Control words
`help`, `save`, `saved`, `unsave`, `rename`, `key …`, `ai on|off`, `explain …` are handled before any tier. They print to stderr and return `info`.

### Tier 0: your AI model (optional)
If a key is configured and not paused, `ai.suggest()` sends your sentence plus distro and shell to the provider and expects JSON `{"command", "explain", "fill"}`. Any error (network, 401, 429, bad JSON) raises `AIError`, and the engine silently falls through to tier 1 with a note saying why. See [AI.md](AI.md).

### Tier 1: built-in classifier
`model.predict()` scores the sentence against 75 built-in tasks plus a `none` class. Thresholds in `__main__.py`:

| Constant | Value | Meaning |
|---|---|---|
| `SURE` | 0.85 | above this, the built-in wins outright |
| `MIN_CONFIDENCE` | 0.5 | below this, tier 1 is ignored |
| `NONE_CONFIDENCE` | 0.85 | this sure it's out of scope → skip tier 2 too |
| `STRONG_COVERAGE` | 0.75 | a tldr match covering this much of the sentence beats an unsure tier 1 |

Then a guard: if the sentence has a content word the chosen built-in never saw in training (e.g. "usb" in "list usb devices") and tldr has a strong match containing that word, tldr wins.

The winning task's builder (in `intents.py` / `everyday.py`) uses `slots.py` to pull out package names, files, folders, numbers and URLs and returns the final command.

### Tier 2: tldr lookup
`lookup.search()` ranks 31,220 tldr examples with BM25 (pure Python, gzip'd JSON index). Matches must pass `MIN_SCORE` 6.0 and cover at least half of the sentence's words. If several are close, you get a numbered menu. The chosen example's placeholders are filled with files, paths and URLs from your sentence; anything left stays as `{{blank}}`, which the wrapper won't run until you fill it in.

### Safety
Every path ends in `safety.check()`. The wrapper checks again after you edit. See [SAFETY.md](SAFETY.md).

## Performance

Pure standard-library Python, no numpy at runtime. Startup plus tier 1 is a few tens of milliseconds on an old laptop; the tldr index is loaded only when tier 2 is needed. Tier 0 time is your provider's latency (usually 0.5–3 s); a dim `thinking...` shows while it waits.
