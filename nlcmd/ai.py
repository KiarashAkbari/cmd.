"""Bring your own AI model (optional). With a key set, the AI answers every request.

Setup:   cmd key add        pick a provider, paste the key into a hidden prompt
Status:  cmd key            which provider and model are active
Test:    cmd key test
Model:   cmd key model <name>
Pause:   cmd ai off  /  cmd ai on        (keeps the key)
Remove:  cmd key remove
One-off: cmd --offline <request>          skip the AI for this request

Config:  ~/.config/nlcmd/ai.json  (chmod 600). Env vars win over the file:
         NLCMD_AI_PROVIDER, NLCMD_AI_KEY, NLCMD_AI_MODEL, NLCMD_AI_BASE_URL
What is sent: your request, your distro name and your shell. Nothing else: no files, no paths,
no history. Every answer still goes through cmd.'s safety check and waits for your Enter.
Only the Python standard library is used (urllib), so there is nothing extra to install.
"""
import json
import os
import platform
import re
import sys
import urllib.error
import urllib.request

CONFIG_DIR = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "nlcmd")
CONFIG = os.path.join(CONFIG_DIR, "ai.json")
TIMEOUT = float(os.environ.get("NLCMD_AI_TIMEOUT", "20"))

# name: (label, kind, base_url, needs_key, where to get a key)
PROVIDERS = {
    "openai":     ("OpenAI", "openai", "https://api.openai.com/v1", True, "platform.openai.com/api-keys"),
    "anthropic":  ("Anthropic (Claude)", "anthropic", "https://api.anthropic.com/v1", True, "console.anthropic.com"),
    "gemini":     ("Google Gemini", "gemini", "https://generativelanguage.googleapis.com/v1beta", True, "aistudio.google.com/apikey"),
    "openrouter": ("OpenRouter (hundreds of models)", "openai", "https://openrouter.ai/api/v1", True, "openrouter.ai/keys"),
    "groq":       ("Groq", "openai", "https://api.groq.com/openai/v1", True, "console.groq.com/keys"),
    "deepseek":   ("DeepSeek", "openai", "https://api.deepseek.com/v1", True, "platform.deepseek.com"),
    "mistral":    ("Mistral", "openai", "https://api.mistral.ai/v1", True, "console.mistral.ai"),
    "xai":        ("xAI (Grok)", "openai", "https://api.x.ai/v1", True, "console.x.ai"),
    "together":   ("Together AI", "openai", "https://api.together.xyz/v1", True, "api.together.ai"),
    "ollama":     ("Ollama (local, no key)", "openai", "http://localhost:11434/v1", False, "ollama.com"),
    "lmstudio":   ("LM Studio (local, no key)", "openai", "http://localhost:1234/v1", False, "lmstudio.ai"),
    "custom":     ("Any OpenAI-compatible API", "openai", "", True, "your provider's dashboard"),
}

# Preferred small, fast models: the first one the provider lists wins. Users can set any model.
PREFER = ["gpt-5-mini", "gpt-4.1-mini", "gpt-4o-mini", "claude-haiku", "claude-3-5-haiku", "haiku",
          "gemini-2.5-flash", "gemini-2.0-flash", "flash", "deepseek-chat", "llama-3.3-70b", "llama",
          "mistral-small", "grok-3-mini", "mini", "qwen"]

SYSTEM = """You turn a plain-English request into ONE shell command for the user's Linux machine.
Machine: {distro}; shell: {shell}.
Reply with JSON only, no markdown: {{"command": "...", "explain": "...", "fill": false}}
- command: a single line, ready to run in {shell}. Chain with && or | if needed. Use sudo only when required.
  Prefer tools that ship with {distro}. Never add comments.
- explain: what it does, in at most 15 plain words for a beginner.
- fill: true if the user must replace a part; mark those parts as {{{{like-this}}}} inside command.
- If the request is not something a shell command can do, or is unclear, reply
  {{"command": "", "explain": "<one short sentence why>", "fill": false}}
- Never invent files the user didn't name. Never suggest destroying data unless they clearly asked."""


class AIError(Exception):
    pass


# ---------------------------------------------------------------- config

def load():
    """Active config dict, or None. Env vars override the file."""
    cfg = {}
    try:
        with open(CONFIG, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        pass
    for key, env in (("provider", "NLCMD_AI_PROVIDER"), ("key", "NLCMD_AI_KEY"),
                     ("model", "NLCMD_AI_MODEL"), ("base_url", "NLCMD_AI_BASE_URL")):
        if os.environ.get(env):
            cfg[key] = os.environ[env]
    if not cfg.get("provider") or cfg["provider"] not in PROVIDERS:
        return None
    p = PROVIDERS[cfg["provider"]]
    cfg.setdefault("base_url", p[2])
    cfg["base_url"] = cfg["base_url"] or p[2]
    if p[3] and not cfg.get("key"):
        return None
    if not cfg.get("model") or not cfg.get("base_url"):
        return None
    return cfg


OFFLINE = False      # set by cmd --offline for one request


def active():
    """Config to use for this request, or None (no key, paused, --offline, or NLCMD_OFFLINE set)."""
    if OFFLINE or os.environ.get("NLCMD_OFFLINE"):
        return None
    cfg = load()
    if not cfg or cfg.get("off"):
        return None
    return cfg


def _save(cfg):
    os.makedirs(CONFIG_DIR, mode=0o700, exist_ok=True)
    tmp = CONFIG + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    os.chmod(tmp, 0o600)
    os.replace(tmp, CONFIG)


def _raw():
    try:
        with open(CONFIG, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def mask(key):
    if not key:
        return "(none)"
    return key[:3] + "..." + key[-4:] if len(key) > 10 else "****"


# ---------------------------------------------------------------- http

def _post(url, body, headers):
    data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "cmd.", **headers})
    return _send(req)


def _get(url, headers):
    req = urllib.request.Request(url, headers={"User-Agent": "cmd.", **headers})
    return _send(req)


_DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _send(req):
    local = (req.host or "").split(":")[0] in ("localhost", "127.0.0.1", "::1", "[::1]")
    opener = _DIRECT if local else urllib.request.build_opener()   # Ollama/LM Studio never via a proxy
    try:
        with opener.open(req, timeout=TIMEOUT) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        try:
            detail = json.loads(e.read().decode("utf-8", "replace"))
            detail = detail.get("error", detail)
            detail = detail.get("message", str(detail)) if isinstance(detail, dict) else str(detail)
        except Exception:
            detail = e.reason
        hint = {401: "the key was refused", 403: "the key isn't allowed to do this",
                404: "model or address not found", 429: "rate limit or no credit left"}.get(e.code, "")
        raise AIError(f"HTTP {e.code}{' (' + hint + ')' if hint else ''}: {str(detail)[:160]}")
    except urllib.error.URLError as e:
        raise AIError(f"can't reach {req.host}: {e.reason}")
    except (TimeoutError, OSError) as e:
        raise AIError(f"no answer from {req.host}: {e}")
    except ValueError:
        raise AIError("the reply wasn't JSON")


def _headers(cfg):
    kind = PROVIDERS[cfg["provider"]][1]
    key = cfg.get("key", "")
    if kind == "anthropic":
        return {"x-api-key": key, "anthropic-version": "2023-06-01"}
    if kind == "gemini":
        return {"x-goog-api-key": key}
    h = {"Authorization": f"Bearer {key}"} if key else {}
    if cfg["provider"] == "openrouter":
        h.update({"HTTP-Referer": "https://github.com/KiarashAkbari/cmd.", "X-Title": "cmd."})
    return h


def chat(cfg, system, user, max_tokens=300):
    """Send one message, return the reply text."""
    kind, base = PROVIDERS[cfg["provider"]][1], cfg["base_url"].rstrip("/")
    h = _headers(cfg)
    if kind == "anthropic":
        r = _post(f"{base}/messages", {"model": cfg["model"], "max_tokens": max_tokens, "system": system,
                                       "messages": [{"role": "user", "content": user}]}, h)
        return "".join(b.get("text", "") for b in r.get("content", []) if b.get("type") == "text")
    if kind == "gemini":
        model = _strip_models(cfg["model"])
        r = _post(f"{base}/models/{model}:generateContent",
                  {"systemInstruction": {"parts": [{"text": system}]},
                   "contents": [{"role": "user", "parts": [{"text": user}]}],
                   "generationConfig": {"temperature": 0.1, "maxOutputTokens": max_tokens}}, h)
        try:
            return "".join(p.get("text", "") for p in r["candidates"][0]["content"]["parts"])
        except (KeyError, IndexError):
            raise AIError("Gemini returned no text (blocked or empty)")
    body = {"model": cfg["model"], "messages": [{"role": "system", "content": system},
                                                {"role": "user", "content": user}]}
    if re.match(r"(gpt-5|o\d)", cfg["model"]):
        body["max_completion_tokens"] = max(max_tokens, 2000)    # reasoning models think first
    else:
        body.update({"max_tokens": max_tokens, "temperature": 0.1})
    r = _post(f"{base}/chat/completions", body, h)
    try:
        return r["choices"][0]["message"]["content"] or ""
    except (KeyError, IndexError, TypeError):
        raise AIError("the reply had no message")


def _strip_models(name):
    return name[7:] if name.startswith("models/") else name


def list_models(cfg):
    kind, base = PROVIDERS[cfg["provider"]][1], cfg["base_url"].rstrip("/")
    h = _headers(cfg)
    if kind == "gemini":
        r = _get(f"{base}/models?pageSize=200", h)
        return [_strip_models(m["name"]) for m in r.get("models", [])
                if "generateContent" in m.get("supportedGenerationMethods", [])]
    r = _get(f"{base}/models", h)
    items = r.get("data", r.get("models", []))
    return [m.get("id") or m.get("name") for m in items if isinstance(m, dict) and (m.get("id") or m.get("name"))]


def pick_model(models):
    usable = [m for m in models if not re.search(r"embed|whisper|tts|dall|image|audio|vision-preview|"
                                                  r"moderation|realtime|transcribe|search|guard", m, re.I)]
    for want in PREFER:
        hits = sorted((m for m in usable if want in m.lower()), key=len)
        if hits:
            return hits[0]
    return usable[0] if usable else ""


# ---------------------------------------------------------------- the actual job

def _machine():
    distro = platform.system()
    try:
        with open("/etc/os-release") as f:
            for line in f:
                if line.startswith("PRETTY_NAME="):
                    distro = line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    shell = os.path.basename(os.environ.get("NLCMD_SHELL") or os.environ.get("SHELL") or "bash")
    return distro, shell


def parse(reply):
    """Reply text -> (command, explain). Tolerates code fences and chatty models."""
    text = (reply or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.S).strip()
    m = re.search(r"\{.*\}", text, re.S)
    if m:
        try:
            d = json.loads(m.group(0))
            cmd = str(d.get("command") or "").strip()
            return " ".join(cmd.splitlines()).strip(), str(d.get("explain") or "").strip()
        except ValueError:
            pass
    lines = [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")]
    if len(lines) == 1 and len(lines[0]) < 300:
        return lines[0].lstrip("$ ").strip(), ""
    raise AIError("couldn't read a command in the reply")


def suggest(text, cfg):
    """Ask the model. Returns (command, note). Raises AIError."""
    distro, shell = _machine()
    _thinking(True)
    try:
        reply = chat(cfg, SYSTEM.format(distro=distro, shell=shell), text)
    finally:
        _thinking(False)
    command, why = parse(reply)
    label = f"AI ({cfg['provider']} · {cfg['model']})"
    if not command:
        return "", f"{label}: {why or 'no command for that.'}"
    return command, f"{label}: {why}" if why else label


def explain(target, cfg):
    distro, shell = _machine()
    system = (f"Explain this {shell} command for a Linux beginner on {distro}. Plain text, no markdown. "
              "First line: what it does in one sentence. Then each part on its own line as 'part - meaning'. "
              "End with 'Risk: none/low/high - why'. Max 12 lines.")
    _thinking(True)
    try:
        return chat(cfg, system, target, max_tokens=500).strip()
    finally:
        _thinking(False)


def _thinking(on):
    if not sys.stderr.isatty():
        return
    sys.stderr.write("\x1b[2mthinking...\x1b[0m" if on else "\r\x1b[K")
    sys.stderr.flush()


# ---------------------------------------------------------------- cmd key ...

def _tty_input(prompt, secret=False):
    import getpass
    if secret:
        try:
            return getpass.getpass(prompt, stream=sys.stderr).strip()
        except (EOFError, KeyboardInterrupt):
            return None
    try:
        with open("/dev/tty") as tty:
            sys.stderr.write(prompt); sys.stderr.flush()
            return tty.readline().strip()
    except OSError:
        return None
    except KeyboardInterrupt:
        return None


def setup(provider=None):
    """Interactive: cmd key add [provider]. Returns a message."""
    names = list(PROVIDERS)
    if provider not in PROVIDERS:
        sys.stderr.write("Connect an AI model. cmd. sends it only your request, your distro and your shell.\n\n")
        for i, n in enumerate(names, 1):
            sys.stderr.write(f"  {i:>2}) {PROVIDERS[n][0]}\n")
        ans = _tty_input(f"\nPick 1-{len(names)} (q = cancel): ")
        if not ans or ans.lower() in ("q", "n"):
            return "Cancelled. Nothing changed."
        if ans.isdigit() and 1 <= int(ans) <= len(names):
            provider = names[int(ans) - 1]
        elif ans.lower() in PROVIDERS:
            provider = ans.lower()
        else:
            return "Cancelled: that isn't on the list."
    label, kind, base, needs_key, where = PROVIDERS[provider]
    cfg = {"provider": provider, "base_url": base}
    if provider == "custom" or not needs_key:
        url = _tty_input(f"API address [{base or 'https://.../v1'}]: ")
        if url is None:
            return "Cancelled. Nothing changed."
        cfg["base_url"] = url or base
        if not cfg["base_url"]:
            return "Cancelled: an address like https://api.example.com/v1 is needed."
    if needs_key:
        key = _tty_input(f"Paste your {label} key (hidden; get one at {where}): ", secret=True)
        if not key:
            return "Cancelled. Nothing changed."
        cfg["key"] = key
    try:
        models = list_models(cfg)
    except AIError as e:
        models = []
        sys.stderr.write(f"Couldn't list models ({e}).\n")
    default = pick_model(models)
    shown = f" [{default}]" if default else ""
    model = _tty_input(f"Model{shown} (Enter = default, or type any model name): ")
    if model is None:
        return "Cancelled. Nothing changed."
    cfg["model"] = model or default
    if not cfg["model"]:
        return "Cancelled: no model chosen. Run cmd key add again and type a model name."
    try:
        cmd, _ = suggest("show free disk space", cfg)
        test = f"Test passed: 'show free disk space' -> {cmd}"
    except AIError as e:
        test = f"Saved, but the test failed: {e}. Fix it with cmd key add, or check with cmd key test."
    _save(cfg)
    keyinfo = f" (key {mask(cfg['key'])})" if cfg.get("key") else ""
    return (f"Connected {label} · {cfg['model']}{keyinfo}.\n{test}\n"
            "From now on the AI answers every request; cmd --offline <request> skips it once, "
            "cmd ai off pauses it.")


def status():
    cfg = load()
    if not cfg:
        return ("No AI connected. cmd. works offline with its built-in engine.\n"
                "Connect any model (OpenAI, Claude, Gemini, OpenRouter, Groq, Ollama...):  cmd key add")
    p = PROVIDERS[cfg["provider"]]
    state = "paused (cmd ai on to resume)" if cfg.get("off") else "on: answers every request"
    src = " (from env vars)" if os.environ.get("NLCMD_AI_KEY") or os.environ.get("NLCMD_AI_PROVIDER") else ""
    return (f"AI: {p[0]} · {cfg['model']}{src}\nKey: {mask(cfg.get('key'))}   Address: {cfg['base_url']}\n"
            f"State: {state}\nChange: cmd key add   Model: cmd key model <name>   Remove: cmd key remove")


def test():
    cfg = load()
    if not cfg:
        return "No AI connected yet:  cmd key add"
    try:
        cmd, note = suggest("show free disk space", cfg)
        return f"Works. {note}\n  show free disk space -> {cmd}"
    except AIError as e:
        return f"Not working: {e}"


def set_model(name):
    cfg = _raw()
    if not cfg.get("provider"):
        return "No AI connected yet:  cmd key add"
    cfg["model"] = name
    _save(cfg)
    return f"Model set to {name}. Check it with:  cmd key test"


def models():
    cfg = load()
    if not cfg:
        return "No AI connected yet:  cmd key add"
    try:
        ms = list_models(cfg)
    except AIError as e:
        return f"Couldn't list models: {e}"
    if not ms:
        return "The provider didn't list any models."
    return f"{len(ms)} models (current: {cfg['model']}):\n  " + "\n  ".join(sorted(ms)[:80])


def toggle(on):
    cfg = _raw()
    if not cfg.get("provider"):
        return "No AI connected yet:  cmd key add"
    cfg["off"] = not on
    _save(cfg)
    return "AI is on: it answers every request." if on else "AI paused. cmd. is fully offline until  cmd ai on"


def remove():
    try:
        os.remove(CONFIG)
    except FileNotFoundError:
        return "No AI key was saved."
    return "Key removed from this machine. cmd. is fully offline again."
