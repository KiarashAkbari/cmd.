#!/usr/bin/env bash
# cmd. installer. No root needed. Supports bash and zsh on Linux.
#
#   From a clone:   bash install.sh
#   One line:       curl -fsSL https://raw.githubusercontent.com/KiarashAkbari/cmd./main/install.sh | bash
#
# Installs to ~/.local/share/nlcmd and adds one line to ~/.bashrc and/or ~/.zshrc.
# Remove everything with:  cmd --uninstall
set -euo pipefail

REPO="https://github.com/KiarashAkbari/cmd."
DEST="$HOME/.local/share/nlcmd"
O=$'\e[38;5;208m'; D=$'\e[2m'; B=$'\e[1m'; R=$'\e[0m'
[ -t 1 ] || { O=""; D=""; B=""; R=""; }

step() { printf "  %s%s%s  %s\n" "$D" "$1" "$R" "$2"; }
fail() { printf "%scmd.%s %s\n" "$B" "$R" "$1" >&2; exit 1; }

printf "\n  %scmd%s%s.%s  %ssay it. get the command.%s\n\n" "$B" "$R" "$O" "$R" "$D" "$R"

# 01  python
command -v python3 >/dev/null || fail "needs Python 3.8 or newer:  sudo apt install python3"
python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))' \
    || fail "needs Python 3.8 or newer (you have $(python3 -V 2>&1))."
step "01" "python $(python3 -c 'import platform; print(platform.python_version())')"

# 02  source: this folder, or download it (for curl | bash)
SRC="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || pwd)"
if [ ! -f "$SRC/nlcmd/__main__.py" ]; then
    TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
    if command -v git >/dev/null && git clone -q --depth 1 "$REPO.git" "$TMP/cmd" 2>/dev/null; then
        SRC="$TMP/cmd"
    elif curl -fsSL "$REPO/archive/refs/heads/main.tar.gz" | tar -xz -C "$TMP" 2>/dev/null; then
        SRC="$(find "$TMP" -maxdepth 2 -name nlcmd -type d -printf '%h\n' | head -1)"
    fi
    [ -f "$SRC/nlcmd/__main__.py" ] || fail "couldn't download cmd. from $REPO. Check your connection, or clone it and run bash install.sh."
    step "02" "downloaded"
else
    step "02" "from $SRC"
fi

# 03  copy
mkdir -p "$DEST"
rm -rf "$DEST/nlcmd" "$DEST/shell"
cp -r "$SRC/nlcmd" "$SRC/shell" "$DEST/"
find "$DEST" -name __pycache__ -prune -exec rm -rf {} +
step "03" "installed to ${DEST/#"$HOME"/\~}"

# 04  shell hook
add_line() {  # rc-file  script
    local rc="$1" file="$DEST/shell/$2"
    touch "$rc"
    sed -i '/nlcmd\/shell\/cmd\.\(bash\|zsh\)/d' "$rc"
    echo "[ -f \"$file\" ] && . \"$file\"" >> "$rc"
}
shells=()
if [ -f "$HOME/.bashrc" ] || [ "$(basename "${SHELL:-}")" = "bash" ]; then add_line "$HOME/.bashrc" cmd.bash; shells+=(bash); fi
if [ -f "$HOME/.zshrc" ] || [ "$(basename "${SHELL:-}")" = "zsh" ]; then add_line "$HOME/.zshrc" cmd.zsh; shells+=(zsh); fi
[ ${#shells[@]} -gt 0 ] || fail "found neither bash nor zsh config. Create ~/.bashrc or ~/.zshrc and run again."
step "04" "hooked into ${shells[*]}"

version="$(PYTHONPATH="$DEST" python3 -c 'import nlcmd; print(nlcmd.__version__)')"
printf "\n  %sready%s  cmd. %s\n\n" "$O" "$R" "$version"
printf "  open a new terminal, or run:  %sexec %s%s\n" "$B" "$(basename "${SHELL:-bash}")" "$R"
printf "  then try:                     %scmd how much space is left%s\n" "$B" "$R"
printf "  optional, any AI model:       %scmd key add%s\n\n" "$B" "$R"
