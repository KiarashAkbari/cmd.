# cmd: turn plain English into a Linux command you can review before running.
# Sourced from ~/.bashrc by install.sh. Nothing runs until you press Enter.

NLCMD_HOME="${NLCMD_HOME:-$HOME/.local/share/nlcmd}"

cmd() {
    if [ $# -eq 0 ]; then
        echo "usage: cmd <what you want to do>   e.g.  cmd install firefox"
        return 1
    fi

    local out level suggestion reason note on_empty line
    out="$(PYTHONPATH="$NLCMD_HOME" python3 -m nlcmd "$@")"
    IFS=$'\x1f' read -r level suggestion reason note on_empty <<< "$out"
    [ -n "$note" ] && printf '\e[36m%s\e[0m\n' "$note"

    case "$level" in
        unknown)
            echo "cmd: $reason"
            return 2 ;;
        blocked)
            printf '\e[1;31mBlocked:\e[0m %s\n  reason: %s\n' "$suggestion" "$reason"
            echo "cmd will not run this. Type it yourself if you are sure."
            return 3 ;;
        dangerous)
            printf '\e[1;31mDangerous:\e[0m %s\n' "$reason" ;;
        caution)
            [ -n "$reason" ] && printf '\e[33mNote:\e[0m %s\n' "$reason" ;;
    esac

    # Put the command on an editable line. Enter runs it, Ctrl+C cancels.
    line="$suggestion"
    while :; do
        read -r -e -p "$ " -i "$line" line || { echo; return 130; }
        [ -z "$line" ] && return 0
        case "$line" in
            *"{{"*"}}"*) printf '\e[33mFill in the {{...}} parts first (Ctrl+C to cancel).\e[0m\n' ;;
            *) break ;;
        esac
    done

    # Re-check after editing: the user may have changed it.
    out="$(PYTHONPATH="$NLCMD_HOME" python3 -c 'import sys; from nlcmd import safety; l,r=safety.check(sys.argv[1]); print(l+chr(31)+"; ".join(r))' "$line")"
    IFS=$'\x1f' read -r level reason <<< "$out"
    if [ "$level" = "blocked" ]; then
        printf '\e[1;31mBlocked after edit:\e[0m %s\n' "$reason"; return 3
    fi
    if [ "$level" = "dangerous" ]; then
        local ok
        read -r -p "Type 'yes' to run this dangerous command: " ok
        [ "$ok" = "yes" ] || { echo "Cancelled."; return 130; }
    fi

    history -s "$line"   # so Up-arrow finds the real command
    if [ -n "$on_empty" ] && [ "$line" = "$suggestion" ]; then
        local res st
        res="$(eval "$line")"; st=$?
        if [ -n "$res" ]; then printf '%s\n' "$res"; else echo "$on_empty"; fi
        return $st
    fi
    eval "$line"
}
