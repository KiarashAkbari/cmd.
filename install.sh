#!/usr/bin/env bash
# Installs cmd. for the current user (no root needed). Supports bash and zsh.
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/.local/share/nlcmd"

command -v python3 >/dev/null || { echo "python3 is required"; exit 1; }

mkdir -p "$DEST"
rm -rf "$DEST/nlcmd" "$DEST/shell"
cp -r "$SRC/nlcmd" "$SRC/shell" "$DEST/"

add_line() {  # rc-file  shell-script
    local rc="$1" file="$DEST/shell/$2"
    local line="[ -f \"$file\" ] && . \"$file\""
    touch "$rc"
    sed -i '/nlcmd\/shell\/cmd\.\(bash\|zsh\)/d' "$rc"   # remove old line
    echo "$line" >> "$rc"
    echo "  added to $rc"
}

echo "Installed to $DEST"
[ -f "$HOME/.bashrc" ] && add_line "$HOME/.bashrc" cmd.bash
if [ -f "$HOME/.zshrc" ] || [ "$(basename "${SHELL:-}")" = "zsh" ]; then
    add_line "$HOME/.zshrc" cmd.zsh
fi

echo
echo "Now open a NEW terminal (or run: exec \$SHELL), then try:  cmd install firefox"
