#!/usr/bin/env bash
# Removes cmd. for the current user.
set -eu
for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
    [ -f "$rc" ] && sed -i '/nlcmd\/shell\/cmd\.\(bash\|zsh\)/d' "$rc"
done
rm -rf "$HOME/.local/share/nlcmd" "${XDG_STATE_HOME:-$HOME/.local/state}/nlcmd" \
       "${XDG_CONFIG_HOME:-$HOME/.config}/nlcmd"      # includes your AI key, if you added one
echo "cmd. removed. Open a new terminal to finish."
