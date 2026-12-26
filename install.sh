#!/usr/bin/env bash
# Installs cmd. for the current user (no root needed). Supports bash and zsh.
set -euo pipefail

SRC="$(cd "$(dirname "$0")" && pwd)"
DEST="$HOME/.local/share/nlcmd"

command -v python3 >/dev/null || { echo "cmd. needs python3:  sudo apt install python3"; exit 1; }

mkdir -p "$DEST"
rm -rf "$DEST/nlcmd" "$DEST/shell"
cp -r "$SRC/nlcmd" "$SRC/shell" "$DEST/"
find "$DEST" -name __pycache__ -prune -exec rm -rf {} +

add_line() {  # rc-file  script
    local rc="$1" file="$DEST/shell/$2"
    touch "$rc"
    sed -i '/nlcmd\/shell\/cmd\.\(bash\|zsh\)/d' "$rc"
    echo "[ -f \"$file\" ] && . \"$file\"" >> "$rc"
}

shells=()
if [ -f "$HOME/.bashrc" ]; then add_line "$HOME/.bashrc" cmd.bash; shells+=(bash); fi
if [ -f "$HOME/.zshrc" ] || [ "$(basename "${SHELL:-}")" = "zsh" ]; then
    add_line "$HOME/.zshrc" cmd.zsh; shells+=(zsh)
fi

version="$(PYTHONPATH="$DEST" python3 -c 'import nlcmd; print(nlcmd.__version__)')"
echo "cmd. $version installed for: ${shells[*]:-none}"
echo "Restart your shell to use it:  exec \$SHELL"
