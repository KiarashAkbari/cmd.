# cmd. for zsh: plain English in, Linux command out. Nothing runs until you press Enter.
# Sourced from ~/.zshrc by install.sh.

NLCMD_HOME="${NLCMD_HOME:-$HOME/.local/share/nlcmd}"

_nlcmd_py() { PYTHONPATH="$NLCMD_HOME" python3 -m nlcmd "$@"; }

_nlcmd() {
    emulate -L zsh
    case "$1" in
        ""|-h|--help|-V|--version|--explain|--misses|--forget)
            _nlcmd_py "${@:---help}"; return 0 ;;
        --uninstall)
            bash "$NLCMD_HOME/shell/uninstall.sh"; return ;;
    esac

    local out level suggestion reason note on_empty line ok res st
    out="$(_nlcmd_py "$@")"
    IFS=$'\x1f' read -r level suggestion reason note on_empty <<< "$out"
    [[ -n "$note" ]] && print -P "%F{cyan}${note//\%/%%}%f"

    case "$level" in
        info)
            return 0 ;;
        unknown)
            echo "cmd: $reason"; return 2 ;;
        blocked)
            print -P "%B%F{red}Blocked:%f%b ${suggestion//\%/%%}"
            echo "  reason: $reason"
            echo "cmd. will not run this. Type it yourself if you are sure."
            return 3 ;;
        dangerous)
            print -P "%B%F{red}Dangerous:%f%b ${reason//\%/%%}" ;;
        caution)
            [[ -n "$reason" ]] && print -P "%F{yellow}Note:%f ${reason//\%/%%}" ;;
    esac

    [ -z "$suggestion" ] && return 0   # nothing to run (e.g. explain, or a newer engine than this shell)

    # Editable line, prefilled. Enter runs it, Ctrl+C cancels.
    line="$suggestion"
    while :; do
        vared -p '$ ' line || { echo; return 130; }
        [[ -z "$line" ]] && return 0
        if [[ "$line" == *"{{"*"}}"* ]]; then
            print -P "%F{yellow}Fill in the {{...}} parts first (Ctrl+C to cancel).%f"
        else
            break
        fi
    done

    # Remember edits locally, so frequent fixes can become built-ins (cmd --misses).
    [ "$line" != "$suggestion" ] && _nlcmd_py --log-edit "$*" "$suggestion" "$line"

    # Re-check after editing: the user may have changed it.
    IFS=$'\x1f' read -r level reason <<< "$(_nlcmd_py --check "$line")"
    if [[ "$level" == blocked ]]; then
        print -P "%B%F{red}Blocked after edit:%f%b ${reason//\%/%%}"; return 3
    fi
    if [[ "$level" == dangerous ]]; then
        read -r "ok?Type 'yes' to run this dangerous command: "
        [[ "$ok" == yes ]] || { echo "Cancelled."; return 130; }
    fi

    print -s -- "$line"   # so Up-arrow finds the real command
    if [[ -n "$on_empty" && "$line" == "$suggestion" ]]; then
        res="$(eval "$line")"; st=$?
        if [[ -n "$res" ]]; then print -r -- "$res"; else echo "$on_empty"; fi
        return $st
    fi
    eval "$line"
}

# noglob: so "cmd is port 22 open?" doesn't fail on the "?" wildcard.
alias cmd='noglob _nlcmd'
