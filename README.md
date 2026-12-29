# cmd.

Plain English in, Linux command out. Runs offline on any CPU.

```
$ cmd install firefox
Note: runs as root; installs or upgrades software
$ sudo apt install firefox      <- editable, Enter runs, Ctrl+C cancels
```

## Install (Ubuntu, bash or zsh)
```
git clone https://github.com/KiarashAkbari/cmd..git
cd cmd.
bash install.sh
exec $SHELL
```

## Update
```
git pull
bash install.sh
exec $SHELL
```

## Use
```
cmd help                          # or: cmd what can you do
cmd install firefox
cmd mount drive D                 # attach your Windows D: drive (read-only)
cmd explain tar -xzf a.tgz        # what a command does, in plain English
cmd my laptop is slow             # everyday problems work too
cmd --explain list usb devices    # see what it would do, run nothing
cmd --misses                      # what it couldn't handle, kept only on your machine
cmd --help
cmd --uninstall
```
## Save commands you like
```
cmd whats my ip                   # run something
cmd save                          # saved as 'ip' (named from your words)
cmd save as myip                  # or pick the name; works for commands you typed yourself too
cmd ip                            # run it again (still lands on the editable line)
cmd saved                         # list them
cmd unsave ip                     # remove;  cmd rename <old> <new>  to rename
```
Asking the same words again also gives your saved version. Saved commands stay on your machine
(`~/.local/state/nlcmd/saved.tsv`) and still go through the safety check.

## On the editable line (ideas from fish)
- grey suggestion from your saved commands and history: Right arrow takes it (zsh)
- command name turns green if it exists, red if not; `{{...}}` blanks are highlighted (zsh)
- Up/Down browse history, Tab completes `cmd` words, saved names and files (zsh with descriptions, bash too)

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
1. **Tier 1, tiny model** (~625 KB): a pure-Python int8 classifier picks one of 76 built-in tasks (including everyday problems like a full disk, no sound, Wi-Fi, volume, battery)
   and fills in files, folders and names. About 60 ms total per call.
2. **Tier 2, offline tldr lookup** (~1.9 MB): for anything else, searches ~31,000 examples from
   tldr-pages and shows the 3 closest; you pick one. Tools already installed on your machine and
   well-known tools rank higher. Leftover `{{...}}` parts are yours to fill in. About 0.4 s.
3. Unsure at both tiers: it says so instead of guessing.

Every suggestion passes the safety filter and waits on an editable line for your Enter.
If a folder in the command doesn't exist, or a search finds nothing, it tells you.

## Learning from misses
cmd. keeps a small local list (`~/.local/state/nlcmd/misses.tsv`, max 1000 lines) of requests it
didn't understand, ones that fell back to tldr, and suggestions you edited. Nothing leaves your
machine. `cmd --misses` shows the most common ones; turn them into built-ins in `nlcmd/intents.py`.
Turn it off with `export NLCMD_NO_LOG=1`, clear it with `cmd --forget`.

## Add a task / retrain (dev only)
```
sudo apt install python3-numpy
# edit nlcmd/intents.py, then:
python3 train.py          # tier 1, ~30 s
python3 build_tldr.py     # tier 2 index, downloads tldr-pages
python3 -m unittest discover -s tests -t . -v
```
See what each tier thinks: `cmd --explain list usb devices`

## Status
- [x] Step 1: shell wrapper (bash + zsh) + safety filter
- [x] Step 2: tier 1 tiny model
- [x] Step 3: tier 2 offline tldr lookup
- [ ] Step 4: tier 3 optional small LLM
- [ ] Step 5: packaging

## Credits
Tier-2 examples come from [tldr-pages](https://github.com/tldr-pages/tldr),
(c) the tldr-pages team and contributors, licensed CC BY 4.0.
