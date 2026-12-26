#!/usr/bin/env bash
# Removes cmd. for the current user.
set -eu
for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
    [ -f "$rc" ] && sed -i '/nlcmd\/shell\/cmd\.\(bash\|zsh\)/d' "$rc"
done
rm -rf "$HOME/.local/share/nlcmd" "${XDG_STATE_HOME:-$HOME/.local/state}/nlcmd"
echo "cmd. removed. Open a new terminal to finish."
