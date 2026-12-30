# Bring your own AI

cmd. is offline by default. Connect an AI model and it answers **every** request, with cmd.'s safety check and editable line still in charge.

## Set up

```bash
cmd key add            # interactive: provider → key (hidden) → model → live test
cmd key add groq       # skip the menu
```

The key is typed into a hidden prompt, so it never appears on screen or in your shell history. cmd. lists the provider's models and picks a small, fast one as the default; press Enter to accept or type any model name.

## Providers

| Name | Provider | Default address | Key |
|---|---|---|---|
| `openai` | OpenAI | `https://api.openai.com/v1` | yes |
| `anthropic` | Anthropic (Claude) | `https://api.anthropic.com/v1` | yes |
| `gemini` | Google Gemini | `https://generativelanguage.googleapis.com/v1beta` | yes |
| `openrouter` | OpenRouter | `https://openrouter.ai/api/v1` | yes |
| `groq` | Groq | `https://api.groq.com/openai/v1` | yes |
| `deepseek` | DeepSeek | `https://api.deepseek.com/v1` | yes |
| `mistral` | Mistral | `https://api.mistral.ai/v1` | yes |
| `xai` | xAI (Grok) | `https://api.x.ai/v1` | yes |
| `together` | Together AI | `https://api.together.xyz/v1` | yes |
| `ollama` | Ollama, local | `http://localhost:11434/v1` | no |
| `lmstudio` | LM Studio, local | `http://localhost:1234/v1` | no |
| `custom` | any OpenAI-compatible API | you enter it | yes |

Anthropic and Gemini use their native APIs; everything else uses the OpenAI Chat Completions format. Local addresses (`localhost`, `127.0.0.1`) always bypass HTTP proxies.

**Free and private:** install [Ollama](https://ollama.com), run `ollama pull qwen2.5-coder:1.5b` (or any model), then `cmd key add ollama`. Nothing leaves your machine.

## Commands

| Command | Does |
|---|---|
| `cmd key` | show provider, model, masked key, on/off |
| `cmd key add [provider]` | connect or replace |
| `cmd key test` | send a test request |
| `cmd key models` | list the provider's models |
| `cmd key model <name>` | switch model |
| `cmd ai off` / `cmd ai on` | pause or resume without removing the key |
| `cmd key remove` | delete the key file |
| `cmd --offline <request>` | skip the AI for one request |
| `cmd explain <command>` | with AI on, explained by your model; otherwise from tldr |

## Configuration

`~/.config/nlcmd/ai.json` (or `$XDG_CONFIG_HOME/nlcmd/ai.json`), created with mode `600` in a `700` folder:

```json
{ "provider": "groq", "base_url": "https://api.groq.com/openai/v1", "model": "llama-3.3-70b-versatile", "key": "gsk_…" }
```

Environment variables override the file, so you can keep the key in a password manager instead:

| Variable | |
|---|---|
| `NLCMD_AI_PROVIDER` | one of the names above |
| `NLCMD_AI_KEY` | the key |
| `NLCMD_AI_MODEL` | model name |
| `NLCMD_AI_BASE_URL` | custom address |
| `NLCMD_AI_TIMEOUT` | seconds to wait, default 20 |
| `NLCMD_OFFLINE=1` | never use the AI |

## Privacy

Each request sends exactly:

- the system prompt (rules for the answer format, including your distro name, e.g. `Ubuntu 24.04.1 LTS`, and your shell, e.g. `zsh`)
- your sentence, as typed

Never sent: file contents, folder names, your current directory, history, environment variables, saved commands or the misses log. What the provider does with the request is governed by its own terms.

## Failure behaviour

| Problem | What you see |
|---|---|
| no network, timeout | `AI unavailable (can't reach …); used the offline engine.` plus the offline answer |
| 401 / 403 | `… (the key was refused)` |
| 429 | `… (rate limit or no credit left)` |
| model doesn't exist | `… (model or address not found)`: fix with `cmd key model <name>` |
| model replies with no command | its one-line reason, nothing to run |

## How the answer is parsed

The model is asked for JSON: `{"command": "...", "explain": "...", "fill": false}`. cmd. strips code fences, finds the first JSON object, and joins multi-line commands into one line. A plain one-line reply is also accepted. The command then goes through `safety.check()` like any other.
