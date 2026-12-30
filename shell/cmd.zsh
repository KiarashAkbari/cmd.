# cmd. for zsh: plain English in, Linux command out. Nothing runs until you press Enter.
# Sourced from ~/.zshrc by install.sh.

NLCMD_HOME="${NLCMD_HOME:-$HOME/.local/share/nlcmd}"
_NLCMD_STATE="${XDG_STATE_HOME:-$HOME/.local/state}/nlcmd"

_nlcmd_py() { NLCMD_SHELL=zsh PYTHONPATH="$NLCMD_HOME" python3 -m nlcmd "$@"; }

# The last command you ran in this shell that isn't a cmd call (for "cmd save").
_nlcmd_last_run() {
    local l
    local raw; raw="$(fc -ln -20 -1 2>/dev/null)"
    for l in ${(Oa)${(f)raw}}; do
        [[ "$l" == (cmd|cmd\ *|_nlcmd*|noglob\ _nlcmd*) || -z "${l// }" ]] && continue
        print -r -- "$l"; return
    done
}

# --- fish-style help on the editable line: grey suggestions + colors ---------------
typeset -ga _nlcmd_ghosts
typeset -g _nlcmd_editing=0

_nlcmd_redraw() {
    (( _nlcmd_editing )) || return 0
    POSTDISPLAY=""
    region_highlight=()
    local first="${${(z)BUFFER}[1]}" ex
    if [[ -n "$first" ]]; then          # command name: green if it exists, red if not
        [[ "$first" == sudo ]] && first="${${(z)BUFFER}[2]}"
        if [[ -n "$first" ]]; then
            ex=${BUFFER[(i)$first]}
            if (( $+commands[$first] || $+builtins[$first] || $+functions[$first] || $+aliases[$first] )); then
                region_highlight+=("$((ex-1)) $((ex-1+${#first})) fg=green")
            else
                region_highlight+=("$((ex-1)) $((ex-1+${#first})) fg=red")
            fi
        fi
    fi
    local rest="$BUFFER" off=0 MATCH MBEGIN MEND   # {{blanks}} still to fill: highlighted
    while [[ "$rest" =~ '\{\{[^}]*\}\}' ]]; do
        region_highlight+=("$((off+MBEGIN-1)) $((off+MEND)) fg=black,bg=yellow")
        off=$((off+MEND)); rest="${rest[MEND+1,-1]}"
    done
    if (( ${#BUFFER} >= 2 && CURSOR == ${#BUFFER} )); then   # grey suggestion from saved + history
        local hit="${_nlcmd_ghosts[(r)${(b)BUFFER}?*]}"
        if [[ -n "$hit" ]]; then
            POSTDISPLAY="${hit#$BUFFER}"
            region_highlight+=("${#BUFFER} $((${#BUFFER}+${#POSTDISPLAY})) fg=8")
        fi
    fi
}

_nlcmd_accept_ghost() {   # Right arrow / End: take the grey suggestion, else move as usual
    if (( _nlcmd_editing )) && [[ -n "$POSTDISPLAY" && $CURSOR -eq ${#BUFFER} ]]; then
        BUFFER+="$POSTDISPLAY"; POSTDISPLAY=""; CURSOR=${#BUFFER}
    else
        zle .forward-char
    fi
}
zle -N _nlcmd_accept_ghost
autoload -Uz add-zle-hook-widget 2>/dev/null

# If you already use zsh-autosuggestions / zsh-syntax-highlighting (or similar), they do this
# job on the editable line too, so cmd. stays out of their way and adds nothing to zle.
_nlcmd_own_ui() {
    [[ -n "$NLCMD_NO_UI" ]] && return 1
    (( $+functions[_zsh_highlight] || $+functions[_zsh_autosuggest_start] \
       || $+functions[_zsh_autosuggest_bind_widgets] || $+functions[_zsh_highlight_bind_widgets] \
       || $+functions[fast-highlight-process] || $+functions[_zsh_autocomplete__main] )) && return 1
    (( $+functions[add-zle-hook-widget] )) || return 1
    return 0
}

_nlcmd_edit() {   # vared; grey suggestions + colors only while this line is being edited
    if ! _nlcmd_own_ui; then
        vared -h -p '$ ' line; return
    fi
    local raw hist k r1 r2
    raw="$(awk -F'\t' 'NF>=3 {print $3}' "$_NLCMD_STATE/saved.tsv" 2>/dev/null)"
    hist="$(fc -ln 1 2>/dev/null)"
    local -a h; h=( ${(Oa)${(f)hist}} ); h=( ${(u)h[1,2000]} )
    _nlcmd_ghosts=( ${(f)raw} $h )
    r1="$(bindkey '^[[C')"; r2="$(bindkey '^[OC')"
    bindkey '^[[C' _nlcmd_accept_ghost; bindkey '^[OC' _nlcmd_accept_ghost
    add-zle-hook-widget line-pre-redraw _nlcmd_redraw
    _nlcmd_editing=1
    vared -h -p '$ ' line; k=$?
    _nlcmd_editing=0
    add-zle-hook-widget -d line-pre-redraw _nlcmd_redraw
    bindkey '^[[C' "${r1##* }"; bindkey '^[OC' "${r2##* }"
    return $k
}

_nlcmd() {
    emulate -L zsh
    local out
    case "$1" in
        ""|-h|--help|-V|--version|--explain|--misses|--forget)
            _nlcmd_py "${@:---help}"; return 0 ;;
        --uninstall)
            bash "$NLCMD_HOME/shell/uninstall.sh"; return ;;
        save|keep|fav|favorite|favourite|bookmark)
            out="$(_nlcmd_py --save "$(_nlcmd_last_run)" "$@")" ;;
        *)
            out="$(_nlcmd_py "$@")" ;;
    esac

    local level suggestion reason note on_empty line ok res st
    IFS=$'\x1f' read -r level suggestion reason note on_empty <<< "$out"
    [[ -n "$note" ]] && print -P "%F{cyan}${note//\%/%%}%f"

    case "$level" in
        info)
            return 0 ;;
        unknown)
            echo "cmd: $reason"
            echo "     (cmd help shows what I can do)"
            return 2 ;;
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
        _nlcmd_edit || { echo; return 130; }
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
    mkdir -p "$_NLCMD_STATE" 2>/dev/null && print -r -- "${*//$'\t'/ }"$'\t'"$line" > "$_NLCMD_STATE/last.tsv"
    if [[ -n "$on_empty" && "$line" == "$suggestion" ]]; then
        res="$(eval "$line")"; st=$?
        if [[ -n "$res" ]]; then print -r -- "$res"; else echo "$on_empty"; fi
        return $st
    fi
    eval "$line"
}

# Tab completion with descriptions (like fish): cmd's own words and your saved commands.
_nlcmd_complete() {
    local -a mine words2
    local raw
    raw="$(awk -F'\t' 'NF>=3 {print $1 ":" $3}' "$_NLCMD_STATE/saved.tsv" 2>/dev/null)"
    mine=( ${(f)raw} )
    if (( CURRENT == 2 )); then
        words2=(
            'help:what cmd. can do' 'save:save the last command you ran' 'saved:list your saved commands'
            'unsave:remove a saved command' 'rename:rename a saved command'
            'explain:what a command does, in plain English'
            'key:connect or check your own AI model' 'ai:turn your AI model on or off'
            'install:install an app' 'remove:uninstall an app' 'find:find a file or text'
            'open:open an app, file or link' 'mount:attach a drive, e.g. mount drive D'
            'show:show wifi networks, disk space, logs...' 'kill:stop a program'
            '--offline:skip the AI for this request' '--explain:show what cmd would do, run nothing' '--misses:what cmd could not handle'
            '--version:show the version' '--uninstall:remove cmd.' )
        (( ${#mine} )) && _describe -t saved 'your saved commands' mine
        _describe -t words 'cmd.' words2
    elif [[ "${words[2]}" == key && CURRENT -eq 3 ]]; then
        words2=( 'add:connect a provider (hidden key prompt)' 'test:check it works' 'model:switch model'
                 'models:list models' 'remove:delete the key from this machine' )
        _describe -t key 'cmd key' words2
    elif [[ "${words[2]}" == ai && CURRENT -eq 3 ]]; then
        words2=( 'on:AI answers every request' 'off:pause it, stay offline' )
        _describe -t ai 'cmd ai' words2
    elif [[ "${words[2]}" == (unsave|rename) && CURRENT -eq 3 ]]; then
        _describe -t saved 'your saved commands' mine
    else
        _files
    fi
}
(( $+functions[compdef] )) && { compdef _nlcmd_complete _nlcmd; compdef _nlcmd_complete cmd; }

# noglob: so "cmd is port 22 open?" doesn't fail on the "?" wildcard.
alias cmd='noglob _nlcmd'
