# cmd. for zsh: turn plain English into a Linux command you can review before running.
# Sourced from ~/.zshrc by install.sh. Nothing runs until you press Enter.

NLCMD_HOME="${NLCMD_HOME:-$HOME/.local/share/nlcmd}"

_nlcmd() {
    emulate -L zsh
    if (( $# == 0 )); then
        echo "usage: cmd <what you want to do>   e.g.  cmd install firefox"
        return 1
    fi

    local out level suggestion reason note on_empty line ok res st
    out="$(PYTHONPATH="$NLCMD_HOME" python3 -m nlcmd "$@")"
    IFS=$'\x1f' read -r level suggestion reason note on_empty <<< "$out"
    [[ -n "$note" ]] && print -P "%F{cyan}${note//\%/%%}%f"

    case "$level" in
        unknown)
            echo "cmd: $reason"
            return 2 ;;
        blocked)
            print -P "%B%F{red}Blocked:%f%b $suggestion"
            echo "  reason: $reason"
            echo "cmd will not run this. Type it yourself if you are sure."
            return 3 ;;
        dangerous)
            print -P "%B%F{red}Dangerous:%f%b $reason" ;;
        caution)
            [[ -n "$reason" ]] && print -P "%F{yellow}Note:%f ${reason//\%/%%}" ;;
    esac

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

    # Re-check after editing: the user may have changed it.
    out="$(PYTHONPATH="$NLCMD_HOME" python3 -c 'import sys; from nlcmd import safety; l,r=safety.check(sys.argv[1]); print(l+chr(31)+"; ".join(r))' "$line")"
    IFS=$'\x1f' read -r level reason <<< "$out"
    if [[ "$level" == blocked ]]; then
        print -P "%B%F{red}Blocked after edit:%f%b $reason"; return 3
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
