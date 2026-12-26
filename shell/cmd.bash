# cmd. for bash: plain English in, Linux command out. Nothing runs until you press Enter.
# Sourced from ~/.bashrc by install.sh.

NLCMD_HOME="${NLCMD_HOME:-$HOME/.local/share/nlcmd}"

_nlcmd_py() { PYTHONPATH="$NLCMD_HOME" python3 -m nlcmd "$@"; }

cmd() {
    case "$1" in
        ""|-h|--help|-V|--version|--explain|--misses|--forget)
            _nlcmd_py "${@:---help}"; return 0 ;;
        --uninstall)
            bash "$NLCMD_HOME/shell/uninstall.sh"; return ;;
    esac

    local out level suggestion reason note on_empty line ok res st
    out="$(_nlcmd_py "$@")"
    IFS=$'\x1f' read -r level suggestion reason note on_empty <<< "$out"
    [ -n "$note" ] && printf '\e[36m%s\e[0m\n' "$note"

    case "$level" in
        info)
            return 0 ;;
        unknown)
            echo "cmd: $reason"; return 2 ;;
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
    if [ -n "$on_empty" ] && [ "$line" = "$suggestion" ]; then
        res="$(eval "$line")"; st=$?
        if [ -n "$res" ]; then printf '%s\n' "$res"; else echo "$on_empty"; fi
        return $st
    fi
    eval "$line"
}
