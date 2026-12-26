# cmd.

Plain English in, Linux command out. Runs offline on any CPU.

```
$ cmd install firefox
Note: runs as root; installs or upgrades software
$ sudo apt install firefox      <- editable, Enter runs, Ctrl+C cancels
```

## Install (Ubuntu)
```
bash install.sh && source ~/.bashrc
```

## Test
```
python3 -m unittest discover -s tests -t . -v
```

## Safety
Every command is checked before you see it and again after you edit it:
- safe / caution: shown on an editable line, runs only on Enter
- dangerous (rm, kill, apt remove, shutdown...): you must type `yes`
- blocked (rm -rf /, mkfs, dd to a disk, curl | sh...): never run

## Status
Step 1: shell wrapper + safety filter + 3 stub intents (install, remove, find).
Next: trained tiny intent model (tier 1), offline tldr lookup (tier 2), optional small LLM (tier 3).
