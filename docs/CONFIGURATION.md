# Configuration

cmd. needs no configuration. Everything here is optional.

## Files

| Path | What | Created by |
|---|---|---|
| `~/.local/share/nlcmd/` | the program | `install.sh` |
| `~/.bashrc`, `~/.zshrc` | one line that loads cmd. | `install.sh` |
| `~/.local/state/nlcmd/saved.tsv` | saved commands: name, request, command | `cmd save` |
| `~/.local/state/nlcmd/last.tsv` | the last command cmd. ran (for `cmd save`) | the wrapper |
| `~/.local/state/nlcmd/misses.tsv` | requests it couldn't handle, max 1000 lines | the engine |
| `~/.config/nlcmd/ai.json` | AI provider, model and key (mode 600) | `cmd key add` |

`$XDG_STATE_HOME` and `$XDG_CONFIG_HOME` are respected. `cmd --uninstall` deletes all of the above.

## Environment variables

| Variable | Effect |
|---|---|
| `NLCMD_HOME` | where the program lives (default `~/.local/share/nlcmd`) |
| `NLCMD_NO_LOG=1` | don't log misses |
| `NLCMD_NO_UI=1` | zsh: turn off cmd.'s grey suggestions and colors on the editable line |
| `NLCMD_OFFLINE=1` | never use the AI model |
| `NLCMD_AI_PROVIDER`, `NLCMD_AI_KEY`, `NLCMD_AI_MODEL`, `NLCMD_AI_BASE_URL`, `NLCMD_AI_TIMEOUT` | see [AI.md](AI.md) |

## Flags

| Flag | |
|---|---|
| `cmd --help` | the help menu (same as `cmd help`) |
| `cmd --version` | version |
| `cmd --explain <request>` | show each tier's reasoning, run nothing |
| `cmd --offline <request>` | skip the AI once |
| `cmd --misses` / `cmd --forget` | show / clear the local misses log |
| `cmd --uninstall` | remove everything |

## Plugins

If zsh-autosuggestions, zsh-syntax-highlighting, fast-syntax-highlighting or zsh-autocomplete is loaded, cmd. leaves the editable line to them and adds no zle hooks of its own.
