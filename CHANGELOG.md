# Changelog

## 1.0.0 · 2026-12-30
- Brand: new logo, light and dark banners, app icon, social preview.
- README rewritten; full technical docs in `docs/`.
- License: PolyForm Noncommercial 1.0.0, plus NOTICE for tldr-pages (CC BY 4.0).
- One-line installer: `curl -fsSL …/install.sh | bash`, also used to update.

## 0.8.0
- **Bring your own AI**: `cmd key add` connects OpenAI, Anthropic, Gemini, OpenRouter, Groq, DeepSeek, Mistral, xAI, Together, Ollama, LM Studio or any OpenAI-compatible API. With a key set, the AI answers every request, still safety-checked, still on the editable line. Falls back to the offline engine if it fails.
- `cmd key`, `key test`, `key models`, `key model <name>`, `key remove`, `cmd ai on|off`, `cmd --offline`.
- `cmd explain` uses your AI model when one is connected.
- Safety: `--no-preserve-root` and `sh -c "$(curl …)"` are blocked; home-wipe patterns catch more flag orders.
- Uninstall also removes the AI key.

## 0.7.1
- Fix "maximum nested function level" with zsh-syntax-highlighting / autosuggestions.

## 0.7.0
- Save and reuse commands: `cmd save`, `saved`, `unsave`, `rename`.
- `cmd help` menu; grey suggestions, colors and tab completion on the editable line.

## 0.6.x
- 31 everyday built-ins for beginners, `cmd explain`, readable "why is it slow".

## 0.5.x and earlier
- Tier 1 classifier, tier 2 tldr lookup, safety filter, drive mounting, misses log.
