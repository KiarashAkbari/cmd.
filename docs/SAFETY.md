# Safety

cmd. is built so that a wrong guess costs you nothing.

1. **Nothing runs by itself.** Every suggestion waits on an editable line. Enter runs it, Ctrl+C cancels.
2. **Every command is checked**, wherever it came from: a built-in, tldr-pages, a saved command or your AI model.
3. **It's checked again after you edit it.** Turning a safe command into a dangerous one still triggers the `yes` prompt, or a block.
4. **Blanks must be filled.** A command containing `{{…}}` won't run until you replace it.

## Levels

| Level | Shown as | To run it |
|---|---|---|
| `safe` | plain | Enter |
| `caution` | yellow `Note:` with what it changes | Enter |
| `dangerous` | red `Dangerous:` with why | Enter, then type `yes` |
| `blocked` | red `Blocked:` | never. cmd. refuses; type it yourself if you are truly sure |

The highest matching rule wins.

## Blocked (never runs)

| Pattern | Why |
|---|---|
| `rm -r…` on `/`, `/*`, `~`, `~/`, `~/*`, `$HOME` (any flag order, quoted or not) | recursive delete of / or home |
| `--no-preserve-root` | removes the safety lock on deleting / |
| `mkfs*`, `wipefs` | formats a disk |
| `dd … of=/dev/sd* · nvme* · hd* · vd* · mmcblk*` | overwrites a disk |
| `> /dev/sd*` etc. | writes directly to a disk |
| `:(){ :\|:& };:` | fork bomb |
| `chmod … 777 /` | opens permissions on / |
| `chown -R … /` | changes owner of / |
| `curl … \| sh`, `wget … \| bash` | pipes a download straight into a shell |
| `sh -c "$(curl …)"` | runs a downloaded script |

## Dangerous (needs `yes`)

`rm` · `shred` · emptying the trash · `kill` / `pkill` / `killall` · recursive `chmod` / `chown` · `apt remove / purge / autoremove` · `shutdown` / `reboot` / `poweroff` / `halt` · `systemctl stop / disable / mask` · `fdisk` / `parted` / `gdisk` · moving files in `/etc /usr /bin /boot /lib` · overwriting `/etc/*` · `dd`, and a few more. The exact list lives in [`nlcmd/safety.py`](../nlcmd/safety.py).

## Caution (a note, then Enter)

Anything that changes the system without destroying data: `sudo`, installs and upgrades, writing files, network changes, starting services.

## AI answers

An AI model can be wrong or confidently creative. Its answers get **no special trust**: same rules, same editable line, same `yes`. The prompt also tells it never to invent files or suggest destroying data unless asked, but the safety filter doesn't rely on that.

## Limits

The filter matches patterns; it is not a sandbox. A determined, obfuscated command (variables, `eval`, base64) can slip past pattern matching. That's why the real safety net is rule 1: you read the line before you press Enter.

## Reporting

Found a destructive command that isn't flagged? Open an issue with the command. Safety bugs are fixed first.
