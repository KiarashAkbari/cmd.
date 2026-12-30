<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
    <img src="assets/banner.svg" alt="cmd. Say it. Get the command." width="100%">
  </picture>
</p>

<h3 align="center">Say it. Get the command.</h3>

<p align="center">
Type what you want in plain English. cmd. writes the Linux command, puts it on an editable line,<br>
and waits. Nothing runs until you press Enter.
</p>

<p align="center"><code>v1.0</code> &nbsp;·&nbsp; <code>Linux</code> &nbsp;·&nbsp; <code>bash · zsh</code> &nbsp;·&nbsp; <code>Python 3.8+</code> &nbsp;·&nbsp; <code>3.4 MB</code> &nbsp;·&nbsp; <code>offline by default</code></p>

<br>

```console
$ cmd how much space is left
$ df -h                                   ← editable. Enter runs it, Ctrl+C cancels.

$ cmd install vlc
Note: runs as root; installs or upgrades software
$ sudo apt install vlc

$ cmd delete old.log
Dangerous: deletes files
$ rm old.log
Type 'yes' to run this dangerous command:
```

<br>

## 01 &nbsp; Install

**One line.** Paste this in a terminal:

```bash
curl -fsSL https://raw.githubusercontent.com/KiarashAkbari/cmd./main/install.sh | bash
```

Then open a new terminal (or run `exec $SHELL`) and try `cmd help`.

<details>
<summary><b>Or install from a clone</b></summary>

```bash
git clone https://github.com/KiarashAkbari/cmd..git
cd cmd.
bash install.sh
exec $SHELL
```
</details>

No root, no pip, nothing to compile. It installs to `~/.local/share/nlcmd` and adds one line to your `~/.bashrc` or `~/.zshrc`.
**Needs:** Linux, bash or zsh, Python 3.8 or newer (already on Ubuntu, Debian, Fedora, Mint, Pop!_OS and most others).

<br>

## 02 &nbsp; Use

Type `cmd`, then what you want. No special words to learn.

| You type | You get |
|---|---|
| `cmd install firefox` | `sudo apt install firefox` |
| `cmd my laptop is slow` | the heaviest programs right now, plus a plain-English hint |
| `cmd find notes.txt` | `find ~ -iname notes.txt` |
| `cmd biggest files in downloads` | a sorted list of what's eating space |
| `cmd whats my ip` | `ip -brief address` |
| `cmd mount drive D` | attaches your Windows drive, read-only |
| `cmd show wifi password` | the password of the network you're on |
| `cmd volume 40` &nbsp;·&nbsp; `cmd brightness 70` | done |
| `cmd kill chrome` | `pkill chrome`, after you type `yes` |
| `cmd zip my photos folder` | `tar -czf Pictures.tar.gz ~/Pictures` |
| `cmd explain tar -xzf a.tgz` | what each part means, in plain words |

`cmd help` shows everything, grouped. Anything that isn't built in is looked up in about 31,000 examples from [tldr-pages](https://github.com/tldr-pages/tldr), or answered by your own AI model if you add one (see 05).

> **Tip.** Your shell reads `'` before cmd. does, so write `whats` instead of `what's`, or quote it: `cmd "what's my ip"`.

<br>

## 03 &nbsp; The editable line

The suggestion lands on a normal, editable line, like a command you typed yourself.

| Key | Does |
|---|---|
| `Enter` | run it |
| `Ctrl+C` | cancel, nothing runs |
| `←` `→` | edit anything before running |
| `↑` `↓` | browse your history |
| `Tab` | complete cmd words, saved names and files |
| `→` at the end | take the grey suggestion (zsh) |

In zsh, the command name turns green if it exists and red if it doesn't, and any `{{blank}}` you need to fill in is highlighted. If you already use zsh-autosuggestions or zsh-syntax-highlighting, cmd. steps aside and lets them do it.

<br>

## 04 &nbsp; Safe by default

Every command, wherever it came from (built-in, tldr or AI), goes through the same check before you see it, and again after you edit it.

| Level | Example | What happens |
|---|---|---|
| **safe** | `df -h` | shown, Enter runs it |
| **caution** | `sudo apt install vlc` | shown with a note on what it changes |
| **dangerous** | `rm`, `kill`, `apt remove`, `shutdown` | you must type `yes` |
| **blocked** | `rm -rf /`, `mkfs`, `dd` to a disk, fork bombs, `curl … \| sh` | never runs |

The full rule list is in [docs/SAFETY.md](docs/SAFETY.md).

<br>

## 05 &nbsp; Bring your own AI

cmd. works fully offline. If you want it to handle *anything*, connect any AI model you already pay for, or a free local one.

```bash
cmd key add
```

Pick a provider, paste your key into a hidden prompt (it never lands in your shell history), choose a model, done. From then on the AI answers every request.

| Works with | |
|---|---|
| **Cloud** | OpenAI · Anthropic (Claude) · Google Gemini · OpenRouter · Groq · DeepSeek · Mistral · xAI (Grok) · Together AI |
| **Local, free, no key** | Ollama · LM Studio |
| **Anything else** | any OpenAI-compatible API, with its address |

```bash
cmd key                       # what's connected
cmd key test                  # check it works
cmd key model <name>          # switch model   (cmd key models lists them)
cmd ai off  ·  cmd ai on      # pause it without removing the key
cmd --offline <request>       # skip the AI just this once
cmd key remove                # delete the key from this machine
```

- **What's sent:** your sentence, your distro name and your shell. No files, no folder names, no history.
- **Where the key lives:** `~/.config/nlcmd/ai.json`, readable only by you (`chmod 600`). Env vars work too, see [docs/AI.md](docs/AI.md).
- **Still safe:** AI answers get the same safety check and still wait for your Enter.
- **Never stuck:** if the network or key fails, cmd. falls back to its offline engine and tells you why.

<br>

## 06 &nbsp; Save what you like

```bash
cmd whats my ip               # run something
cmd save                      # saved as 'ip', named from your words
cmd save as myip              # or pick the name (works for commands you typed yourself)
cmd ip                        # run it again, still on the editable line
cmd saved                     # list them
cmd unsave ip                 # remove   ·   cmd rename <old> <new>
```

<br>

## 07 &nbsp; Everything cmd. knows

<details>
<summary><b>75 built-in tasks</b>, no internet needed</summary>

| Area | Ask things like |
|---|---|
| Apps | install, remove, search, update everything, open an app, which version, install a .deb, fix broken packages, apt is locked |
| Files | find a file, find text in files, show / tail / count lines, copy, move, delete, make a folder, zip, unzip, compare two files, recent files, make executable, fix permissions |
| Disk | free space, what's using my disk, biggest files, folder size, free up space, empty the trash, list disks |
| Drives | mount drive D (Windows / USB), unmount |
| Speed | my laptop is slow, what's using CPU / memory, running programs, kill a program, temperature, uptime |
| Network | my IP, public IP, am I online, is a site down, ping, is a port open, download a file, share a folder with my phone |
| Wi-Fi & Bluetooth | list networks, connect, show password, restart Wi-Fi, turn Wi-Fi / Bluetooth on or off |
| Sound & screen | volume, brightness, no sound, screenshot, keep the screen awake |
| Services | start, stop, restart, status |
| System | OS version, CPU info, battery, logs, shut down now or later, reboot, who am I, change password, add a user, make an SSH key, search my history |
</details>

Plus about **31,000 tldr-pages examples** for everything else, and `cmd explain <command>` for any command you find online.

<br>

## 08 &nbsp; Private

- Offline unless you connect an AI. No accounts, no telemetry.
- Requests it couldn't handle are logged **on your machine only** so you can see them (`cmd --misses`) and clear them (`cmd --forget`). Turn logging off with `export NLCMD_NO_LOG=1`.

<br>

## 09 &nbsp; Update · Uninstall

```bash
curl -fsSL https://raw.githubusercontent.com/KiarashAkbari/cmd./main/install.sh | bash   # update
cmd --uninstall                                                                          # remove everything
```

Uninstall removes the program, the shell line, your saved commands, the local log and your AI key.

<br>

## 10 &nbsp; FAQ

<details><summary><b>Does it need a GPU or a big download?</b></summary>
No. The whole thing is 3.4 MB and runs on any CPU in a few milliseconds. The built-in model is a tiny classifier written in pure Python.
</details>

<details><summary><b>Can it run something without me knowing?</b></summary>
No. Every command waits on an editable line for your Enter. Dangerous ones also need you to type <code>yes</code>, and the worst ones are blocked outright.
</details>

<details><summary><b>Which distros?</b></summary>
Built for Ubuntu and Debian-based systems (<code>apt</code>). Most commands work on any Linux; package commands assume apt unless your AI model is connected, which writes for your distro.
</details>

<details><summary><b>It got something wrong.</b></summary>
Edit the line before pressing Enter. cmd. remembers your fix locally; <code>cmd --misses</code> shows what to improve. Or open an issue with the request you typed.
</details>

<details><summary><b><code>cmd</code> clashes with another command.</b></summary>
cmd. defines a shell alias called <code>cmd</code>. If you need the other one, run it with its full path or <code>command cmd</code>.
</details>

<br>

## Docs

| | |
|---|---|
| [Architecture](docs/ARCHITECTURE.md) | how a sentence becomes a command, tier by tier |
| [Safety](docs/SAFETY.md) | every rule, and how it's checked |
| [Bring your own AI](docs/AI.md) | providers, config, env vars, privacy |
| [Model & data](docs/MODEL.md) | the tiny classifier, training, the tldr index |
| [Configuration](docs/CONFIGURATION.md) | files, folders and environment variables |
| [Contributing](docs/CONTRIBUTING.md) | add a built-in, run the tests |
| [Changelog](CHANGELOG.md) | |

<br>

## License

cmd. is **source-available** under the [PolyForm Noncommercial License 1.0.0](LICENSE).
Free to use, study, change and share for any **noncommercial** purpose: personal use, learning, research, schools, charities.
**Commercial use**, including selling it, bundling it into a paid product or service, or using it inside a company, needs a separate license from the author. Open an issue to ask.

The tldr-pages examples bundled in `nlcmd/tldr.idx.gz` are © the tldr-pages contributors under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [NOTICE](NOTICE).

<br>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo-dark.svg">
    <img src="assets/logo.svg" alt="cmd." height="28">
  </picture>
  <br>
  <sub>Made by <a href="https://github.com/KiarashAkbari">Kiarash Akbari</a></sub>
</p>
