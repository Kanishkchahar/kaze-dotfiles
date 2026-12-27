# ~/.zshrc
# Zsh Configuration — Rosé Pine Theme & Modern CLI Integration

# Force terminal colors even when the desktop session exports NO_COLOR=1.
unset NO_COLOR

# Prefer installed helpers, without accumulating duplicate paths on reload.
typeset -U path
path=("$HOME/.local/bin" $path)

# ── 1. HISTORY SETTINGS ──────────────────────────────────────
HISTFILE=~/.zsh_history
HISTSIZE=100000
SAVEHIST=100000
setopt HIST_IGNORE_DUPS SHARE_HISTORY APPEND_HISTORY INC_APPEND_HISTORY

# ── 2. SHELL OPTIONS ─────────────────────────────────────────
setopt AUTO_CD              # Type directory name to cd into it
setopt INTERACTIVE_COMMENTS # Allow inline #comments in shell
unsetopt BEEP

# ── 3. COLORS & EXPORTS (Rosé Pine) ───────────────
autoload -U colors && colors

if [ -r "$HOME/.config/kitty-setup/shell/colors.sh" ]; then
    . "$HOME/.config/kitty-setup/shell/colors.sh"
fi

# ── 4. COMPLETION SYSTEM (FAST CACHED & CASE-INSENSITIVE) ───
# Extra completions for common tools (docker, cargo, nix, etc.)
[ -d ~/.zsh/zsh-completions/src ] && fpath=(~/.zsh/zsh-completions/src $fpath)
[ -d /usr/share/zsh/site-functions ] && fpath=(/usr/share/zsh/site-functions $fpath)

autoload -Uz compinit
# Check dump file age once a day to keep shell startup fast
() {
    setopt localoptions extendedglob
    local dump="${ZDOTDIR:-$HOME}/.zcompdump"
    if [[ -n "$dump"(#qN.mh-24) && -O "$dump" && ! -L "$dump" ]]; then
        compinit -C
    else
        compinit
    fi
}

# Enable menu selection
zstyle ':completion:*' menu select

# Case-insensitive (all), partial-word, and substring completion
# e.g., 'cd doc' matches 'Documents', 'cd down' matches 'Downloads'
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}' 'r:|[._-]=* r:|=*' 'l:|=* r:|=*'
zstyle ':completion:*' list-colors "${(s.:.)LS_COLORS}"

# Automatic directory correction & case tolerance for cd
setopt CORRECT
setopt CDABLE_VARS
setopt AUTO_CD

# Case-insensitive cd helper fallback for Linux case-sensitive filesystems
cd() {
    if [[ "$#" -eq 0 ]]; then
        builtin cd
        return
    fi
    if [[ "$#" -gt 1 || "$1" == -* ]]; then
        builtin cd "$@"
        return
    fi
    if builtin cd -- "$1" 2>/dev/null; then
        return 0
    fi
    # Case-insensitive fallback for single-segment relative directory names
    if [[ "$1" != */* ]]; then
        local match
        match=$(find . -maxdepth 1 -type d -iname "$1" 2>/dev/null | head -n 1)
        if [[ -n "$match" ]]; then
            builtin cd -- "$match"
            return
        fi
    fi
    builtin cd -- "$1"
}



# ── 5. KEYBINDINGS & HISTORY SEARCH ──────────────────────────
autoload -U up-line-or-beginning-search down-line-or-beginning-search
zle -N up-line-or-beginning-search
zle -N down-line-or-beginning-search

bindkey "^[[A" up-line-or-beginning-search
bindkey "^[[B" down-line-or-beginning-search
bindkey "^P"   up-line-or-beginning-search
bindkey "^N"   down-line-or-beginning-search

# Word & Line Navigation
bindkey "^[[1;5C" forward-word
bindkey "^[[1;5D" backward-word
bindkey "^[f"      forward-word
bindkey "^[b"      backward-word
bindkey "^[[H"     beginning-of-line
bindkey "^[[F"     end-of-line
bindkey "^?"       backward-delete-char

# ── 6. FZF & ZOXIDE INTEGRATION ──────────────────────────────
# fzf keybindings & popup styling (built-in generator or fallback)
if command -v fzf >/dev/null 2>&1; then
    # Prefer packaged scripts. Older distributions may only ship the generator.
    if [[ -r /usr/share/fzf/key-bindings.zsh && -r /usr/share/fzf/completion.zsh ]]; then
        source /usr/share/fzf/key-bindings.zsh
        source /usr/share/fzf/completion.zsh
    elif _fzf_init=$(fzf --zsh 2>/dev/null); then
        eval "$_fzf_init"
    else
        for _fzf_kb in \
            /usr/share/fzf/shell/key-bindings.zsh \
            /usr/share/fzf/key-bindings.zsh \
            /usr/share/doc/fzf/examples/key-bindings.zsh \
            /etc/profile.d/fzf-key-bindings.zsh \
            "$HOME/.fzf.zsh"; do
            if [ -f "$_fzf_kb" ]; then
                source "$_fzf_kb"
                break
            fi
        done
        unset _fzf_kb

        for _fzf_comp in \
            /usr/share/fzf/shell/completion.zsh \
            /usr/share/fzf/completion.zsh \
            /usr/share/doc/fzf/examples/completion.zsh \
            /etc/profile.d/fzf-completion.zsh; do
            if [ -f "$_fzf_comp" ]; then
                source "$_fzf_comp"
                break
            fi
        done
        unset _fzf_comp
    fi
    unset _fzf_init
fi

# zoxide initialization
if command -v zoxide >/dev/null 2>&1; then
    eval "$(zoxide init zsh)"
fi

# ── 7. AUTOSUGGESTIONS & SYNTAX HIGHLIGHTING ─────────────────
for _p in ~/.zsh/zsh-autosuggestions/zsh-autosuggestions.zsh \
          /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh; do
    if [ -f "$_p" ]; then
        source "$_p"
        break
    fi
done
unset _p
# High visibility suggestion preview (Subtext contrast on pitch-black)
ZSH_AUTOSUGGEST_HIGHLIGHT_STYLE="fg=#6e6a86,italic"



# Remind you when an alias exists for a command you just typed
# `source` is a shell builtin commonly used with a config path, so don't
# suggest replacing it with an alias (for example, `source ~/.zshrc`).
typeset -ga YSU_IGNORED_ALIASES
YSU_IGNORED_ALIASES+=(source)
for _p in ~/.zsh/zsh-you-should-use/you-should-use.plugin.zsh \
          /usr/share/zsh/plugins/zsh-you-should-use/you-should-use.plugin.zsh; do
    if [ -f "$_p" ]; then
        source "$_p"
        break
    fi
done
unset _p

# fzf-tab (Floating interactive tab-completion popups with previews)
for _p in ~/.zsh/fzf-tab/fzf-tab.plugin.zsh \
          /usr/share/zsh/plugins/fzf-tab/fzf-tab.plugin.zsh; do
    if [ -f "$_p" ]; then
        source "$_p"
        zstyle ':completion:*:git-checkout:*' sort false
        zstyle ':completion:*:descriptions' format '%F{#c4a7e7}[%d]%f'
        zstyle ':completion:*:messages' format '%F{#ebbcba}%d%f'
        zstyle ':completion:*:warnings' format '%F{#eb6f92}No matches for: %d%f'
        zstyle ':fzf-tab:complete:cd:*' fzf-preview 'eza -1 --icons=always --color=always -- "$realpath" 2>/dev/null'
        zstyle ':fzf-tab:*' switch-group '<' '>'
        zstyle ':fzf-tab:*' fzf-flags --color=fg:#e0def4,bg:-1,hl:#f6c177,fg+:#e0def4,bg+:#403d52,hl+:#9ccfd8,pointer:#c4a7e7,prompt:#9ccfd8,border:#c4a7e7
        break
    fi
done
unset _p

# Syntax highlighting (MUST be sourced last among plugins)
for _p in ~/.zsh/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh \
          /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh; do
    if [ -f "$_p" ]; then
        source "$_p"
        break
    fi
done
unset _p

# ── High-Contrast Syntax Highlight Styles (Rosé Pine on Transparent) ──
ZSH_HIGHLIGHT_HIGHLIGHTERS=(main brackets)
typeset -A ZSH_HIGHLIGHT_STYLES
ZSH_HIGHLIGHT_STYLES[default]='fg=#e0def4'                         # Text — base text
ZSH_HIGHLIGHT_STYLES[command]='fg=#9ccfd8,bold'                    # Foam — valid commands
ZSH_HIGHLIGHT_STYLES[builtin]='fg=#9ccfd8,bold'                    # Foam — builtins (cd, echo)
ZSH_HIGHLIGHT_STYLES[alias]='fg=#ebbcba,bold'                      # Rose — aliases
ZSH_HIGHLIGHT_STYLES[function]='fg=#c4a7e7,bold'                   # Iris — functions
ZSH_HIGHLIGHT_STYLES[precommand]='fg=#c4a7e7,bold'                 # Iris — sudo, env, exec
ZSH_HIGHLIGHT_STYLES[path]='fg=#c4a7e7,bold,underline'             # Iris underline — valid paths
ZSH_HIGHLIGHT_STYLES[path_prefix]='fg=#f6c177'                     # Gold — partial paths
ZSH_HIGHLIGHT_STYLES[path_approx]='fg=#f6c177,italic'              # Gold italic — approximate paths
ZSH_HIGHLIGHT_STYLES[single-quoted-argument]='fg=#f6c177'          # Gold — strings
ZSH_HIGHLIGHT_STYLES[double-quoted-argument]='fg=#f6c177'          # Gold — strings
ZSH_HIGHLIGHT_STYLES[dollar-quoted-argument]='fg=#f6c177,bold'     # Gold — $'...' vars
ZSH_HIGHLIGHT_STYLES[dollar-double-quoted-argument]='fg=#ebbcba'   # Rose — $var inside "strings"
ZSH_HIGHLIGHT_STYLES[back-quoted-argument]='fg=#c4a7e7'            # Iris — `substitutions`
ZSH_HIGHLIGHT_STYLES[single-hyphen-option]='fg=#f6c177,bold'       # Gold — flags (-la, -v)
ZSH_HIGHLIGHT_STYLES[double-hyphen-option]='fg=#f6c177,bold'       # Gold — flags (--help, --all)
ZSH_HIGHLIGHT_STYLES[unknown-token]='fg=#eb6f92,bold'              # Love — unrecognized / typos
ZSH_HIGHLIGHT_STYLES[reserved-word]='fg=#c4a7e7,bold'              # Iris — if/for/while
ZSH_HIGHLIGHT_STYLES[assign]='fg=#9ccfd8'                          # Foam — VAR=val
ZSH_HIGHLIGHT_STYLES[commandseparator]='fg=#eb6f92,bold'           # Love — ; | && ||
ZSH_HIGHLIGHT_STYLES[redirection]='fg=#eb6f92,bold'                # Love — > >> < |
ZSH_HIGHLIGHT_STYLES[globbing]='fg=#eb6f92,bold'                   # Love — * ? globs
ZSH_HIGHLIGHT_STYLES[comment]='fg=#6e6a86,italic'                  # Muted — # comments
ZSH_HIGHLIGHT_STYLES[named-fd]='fg=#9ccfd8'                        # Foam — file descriptors
ZSH_HIGHLIGHT_STYLES[numeric-fd]='fg=#9ccfd8'                      # Foam — numeric fds
ZSH_HIGHLIGHT_STYLES[arg0]='fg=#e0def4'                            # Text — command arguments

# History substring search (source AFTER syntax highlighting)
for _p in ~/.zsh/zsh-history-substring-search/zsh-history-substring-search.zsh \
          /usr/share/zsh/plugins/zsh-history-substring-search/zsh-history-substring-search.zsh; do
    if [ -f "$_p" ]; then
        source "$_p"
        break
    fi
done
unset _p
if type history-substring-search-up &>/dev/null; then
    bindkey '^[[A' history-substring-search-up
    bindkey '^[[B' history-substring-search-down
fi

# ── 8. STARSHIP PROMPT ───────────────────────────────────────
if [[ "$TERM" != "dumb" ]] && command -v starship >/dev/null 2>&1; then
    eval "$(starship init zsh)"
fi

# Shared aliases and Fastfetch layout helper (also used by Bash).
[[ -r "$HOME/.config/kitty-setup/shell/common.sh" ]] && source "$HOME/.config/kitty-setup/shell/common.sh"
alias reload='source ~/.zshrc'
[[ -s /etc/grc.zsh ]] && source /etc/grc.zsh

# Keep GRC's Docker coloring while avoiding its blue background on container names.
if (( $+commands[docker] && $+commands[grc] )); then
    docker() {
        if [[ "${1-}" == ps && -r "$HOME/.config/grc/conf.dockerps" ]]; then
            grc --colour=auto --config "$HOME/.config/grc/conf.dockerps" "${commands[docker]}" "$@"
        else
            grc --colour=auto "${commands[docker]}" "$@"
        fi
    }
fi

ffw() {
    local _ff_bin
    _ff_bin=$(whence -p fastfetch 2>/dev/null) || return 127
    if [[ -n "${KITTY_LISTEN_ON:-}" ]] && command -v kitten >/dev/null 2>&1; then
        kitten @ launch --type=window --location=vsplit --keep-focus \
            --title "Fastfetch animation" --cwd=current \
            "$_ff_bin" --dynamic-interval 100 "$@" >/dev/null
    else
        # Fallback for terminals without Kitty remote control.
        "$_ff_bin" --dynamic-interval 100 "$@"
    fi
}

# ── 10. INTERACTIVE COMMAND SEARCH & INSTALL HELPERS ─────────

_kitty_setup_alias_rows() {
    local aname aval
    for aname in "${(@k)aliases}"; do
        aval=${aliases[$aname]}
        printf "%-12s | %-16s | alias %s\n" "Custom Alias" "$aname" "${aval//$'\n'/ }"
    done
}

_kitty_setup_insert() {
    if zle; then
        BUFFER="$1"
        CURSOR=${#BUFFER}
    else
        # Direct calls from the prompt (scmd) populate the next input line.
        print -rz -- "$1"
    fi
}

search-cmds-widget() {
    search-cmds
    zle redisplay
}
zle -N search-cmds-widget
bindkey "^[s" search-cmds-widget   # Alt+S shortcut
bindkey "^[S" search-cmds-widget

_kitty_project_widget() {
    zle -I
    kitty-project
    zle reset-prompt
}
zle -N _kitty_project_widget
bindkey "^[p" _kitty_project_widget

# ── Smart Auto-run Fastfetch on Shell Launch ──
if [[ -o interactive ]] && [[ -t 1 ]] && [[ "$TERM" != "dumb" ]] && command -v fastfetch >/dev/null 2>&1; then
    # Skip running inside tmux sessions to avoid cluttering split panes
    if [[ -z "$TMUX" ]]; then
        typeset -f _kitty_setup_fastfetch_startup >/dev/null && _kitty_setup_fastfetch_startup
    fi
fi

# Generated for envman. Do not edit.
[ -s "$HOME/.config/envman/load.sh" ] && source "$HOME/.config/envman/load.sh"

export SSH_AUTH_SOCK="$XDG_RUNTIME_DIR/ssh-agent.socket"

# Preserve the optional SLSsteam command path when it is installed.
if [[ -d "$HOME/.local/share/SLSsteam/path" ]]; then
    export PATH="$HOME/.local/share/SLSsteam/path:$PATH"
fi
