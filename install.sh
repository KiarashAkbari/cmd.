#!/usr/bin/env bash
# Installs cmd for the current user (no root needed).
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/.local/share/nlcmd"
LINE='[ -f "$HOME/.local/share/nlcmd/shell/cmd.bash" ] && . "$HOME/.local/share/nlcmd/shell/cmd.bash"'

command -v python3 >/dev/null || { echo "python3 is required"; exit 1; }

if type -t cmd >/dev/null 2>&1 && ! grep -qF "nlcmd/shell/cmd.bash" "$HOME/.bashrc" 2>/dev/null; then
    echo "Warning: 'cmd' already exists on this system ($(type -t cmd)). It will be shadowed in bash."
fi

mkdir -p "$DEST"
rm -rf "$DEST/nlcmd" "$DEST/shell"
cp -r "$SRC/nlcmd" "$SRC/shell" "$DEST/"

grep -qF "nlcmd/shell/cmd.bash" "$HOME/.bashrc" 2>/dev/null || echo "$LINE" >> "$HOME/.bashrc"

echo "Installed to $DEST"
echo "Run:  source ~/.bashrc   then try:  cmd install firefox"
