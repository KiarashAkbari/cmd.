# cmd. for bash: plain English in, Linux command out. Nothing runs until you press Enter.
# Sourced from ~/.bashrc by install.sh.

NLCMD_HOME="${NLCMD_HOME:-$HOME/.local/share/nlcmd}"

_NLCMD_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/nlcmd"

_nlcmd_py() { NLCMD_SHELL=bash PYTHONPATH="$NLCMD_HOME" python3 -m nlcmd "$@"; }

# The last command you ran in this shell that isn't a cmd call (for "cmd save").
_nlcmd_last_run() {
    local l
    while IFS= read -r l; do
        l="${l#"${l%%[![:space:]]*}"}"
        case "$l" in ""|cmd|"cmd "*|_nlcmd*) continue ;; esac
        printf '%s\n' "$l"; return
    done < <(fc -ln -20 -1 2>/dev/null | tac)
}

cmd() {
    case "$1" in
        ""|-h|--help|-V|--version|--explain|--misses|--forget)
            _nlcmd_py "${@:---help}"; return 0 ;;
        --uninstall)
            bash "$NLCMD_HOME/shell/uninstall.sh"; return ;;
    esac

    local out level suggestion reason note on_empty line ok res st
    case "$1" in
        save|keep|fav|favorite|favourite|bookmark) out="$(_nlcmd_py --save "$(_nlcmd_last_run)" "$@")" ;;
        *) out="$(_nlcmd_py "$@")" ;;
    esac
    IFS=$'\x1f' read -r level suggestion reason note on_empty <<< "$out"
    [ -n "$note" ] && printf '\e[36m%s\e[0m\n' "$note"

    case "$level" in
        info)
            return 0 ;;
        unknown)
            echo "cmd: $reason"
            echo "     (cmd help shows what I can do)"
            return 2 ;;
        blocked)
            printf '\e[1;31mBlocked:\e[0m %s\n  reason: %s\n' "$suggestion" "$reason"
            echo "cmd. will not run this. Type it yourself if you are sure."
            return 3 ;;
        dangerous)
            printf '\e[1;31mDangerous:\e[0m %s\n' "$reason" ;;
        caution)
            [ -n "$reason" ] && printf '\e[33mNote:\e[0m %s\n' "$reason" ;;
    esac

    [ -z "$suggestion" ] && return 0   # nothing to run (e.g. explain, or a newer engine than this shell)

    # Editable line, prefilled. Enter runs it, Ctrl+C cancels.
    line="$suggestion"
    while :; do
        read -r -e -p "$ " -i "$line" line || { echo; return 130; }
        [ -z "$line" ] && return 0
        case "$line" in
            *"{{"*"}}"*) printf '\e[33mFill in the {{...}} parts first (Ctrl+C to cancel).\e[0m\n' ;;
            *) break ;;
        esac
    done

    # Remember edits locally, so frequent fixes can become built-ins (cmd --misses).
    [ "$line" != "$suggestion" ] && _nlcmd_py --log-edit "$*" "$suggestion" "$line"

    # Re-check after editing: the user may have changed it.
    IFS=$'\x1f' read -r level reason <<< "$(_nlcmd_py --check "$line")"
    if [ "$level" = "blocked" ]; then
        printf '\e[1;31mBlocked after edit:\e[0m %s\n' "$reason"; return 3
    fi
    if [ "$level" = "dangerous" ]; then
        read -r -p "Type 'yes' to run this dangerous command: " ok
        [ "$ok" = "yes" ] || { echo "Cancelled."; return 130; }
    fi

    history -s "$line"   # so Up-arrow finds the real command
    mkdir -p "$_NLCMD_STATE" 2>/dev/null && printf '%s\t%s\n' "${*//$'\t'/ }" "$line" > "$_NLCMD_STATE/last.tsv"
    if [ -n "$on_empty" ] && [ "$line" = "$suggestion" ]; then
        res="$(eval "$line")"; st=$?
        if [ -n "$res" ]; then printf '%s\n' "$res"; else echo "$on_empty"; fi
        return $st
    fi
    eval "$line"
}

# Tab completion: cmd's own words and your saved commands.
_nlcmd_complete_bash() {
    local cur="${COMP_WORDS[COMP_CWORD]}" names
    names="$(awk -F'\t' 'NF>=3{print $1}' "$_NLCMD_STATE/saved.tsv" 2>/dev/null)"
    if [ "$COMP_CWORD" -eq 1 ]; then
        COMPREPLY=( $(compgen -W "help save saved unsave rename explain key ai install remove find open mount show kill --offline --explain --misses --version --uninstall $names" -- "$cur") )
    elif [ "$COMP_CWORD" -eq 2 ] && [ "${COMP_WORDS[1]}" = key ]; then
        COMPREPLY=( $(compgen -W "add test model models remove" -- "$cur") )
    elif [ "$COMP_CWORD" -eq 2 ] && [ "${COMP_WORDS[1]}" = ai ]; then
        COMPREPLY=( $(compgen -W "on off" -- "$cur") )
    elif [ "$COMP_CWORD" -eq 2 ] && { [ "${COMP_WORDS[1]}" = unsave ] || [ "${COMP_WORDS[1]}" = rename ]; }; then
        COMPREPLY=( $(compgen -W "$names" -- "$cur") )
    else
        COMPREPLY=( $(compgen -f -- "$cur") )
    fi
}
complete -F _nlcmd_complete_bash cmd 2>/dev/null
