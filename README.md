# cmd.

Plain English in, Linux command out. Runs offline on any CPU.

```
$ cmd install firefox
Note: runs as root; installs or upgrades software
$ sudo apt install firefox      <- editable, Enter runs, Ctrl+C cancels
```

## Install (Ubuntu, bash or zsh)
```
bash install.sh
exec $SHELL        # or open a new terminal
```
Tip: the shell reads `'` before cmd. does, so write `whats` / `where is`, or quote the request:
`cmd "what's my ip"`.

## Test
```
python3 -m unittest discover -s tests -t . -v
```

## Safety
Every command is checked before you see it and again after you edit it:
- safe / caution: shown on an editable line, runs only on Enter
- dangerous (rm, kill, apt remove, shutdown...): you must type `yes`
- blocked (rm -rf /, mkfs, dd to a disk, curl | sh...): never run

## How it works
Tier 1 (this step): a tiny int8 linear classifier (~600 KB, pure Python, no numpy at runtime)
picks one of 37 tasks, then slot rules fill in names, files and folders. Under ~1 ms per request.
Unsure -> it says so instead of guessing.

## Add a task / retrain (dev only)
```
sudo apt install python3-numpy
# edit nlcmd/intents.py, then:
python3 train.py
python3 -m unittest discover -s tests -t . -v
```
`cmd --explain <text>` is not wired yet; use `python3 -m nlcmd --explain <text>` to see top guesses.

## Status
- [x] Step 1: shell wrapper + safety filter
- [x] Step 2: tier 1 tiny model (37 tasks)
- [ ] Step 3: tier 2 offline tldr lookup
- [ ] Step 4: tier 3 optional small LLM
- [ ] Step 5: packaging
