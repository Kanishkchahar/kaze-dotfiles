# .bashrc - Enhanced Bash Configuration with Rosé Pine & Modern CLI

# Force terminal colors even when the desktop session exports NO_COLOR=1.
unset NO_COLOR

# Source global definitions
if [ -f /etc/bashrc ]; then
    . /etc/bashrc
fi

# User specific environment & PATH
if ! [[ "$PATH" =~ "$HOME/.local/bin" ]]; then
    PATH="$HOME/.local/bin:$HOME/bin:$PATH"
fi
export PATH

# ── 0. CASE-INSENSITIVE COMPLETION & NAVIGATION ──────────────
bind 'set completion-ignore-case on' 2>/dev/null || true
bind 'set show-all-if-ambiguous on' 2>/dev/null || true
bind 'set menu-complete-display-prefix on' 2>/dev/null || true
shopt -s nocaseglob 2>/dev/null || true   # Case-insensitive filename expansion
shopt -s cdspell 2>/dev/null || true      # Correct minor spelling errors in cd
shopt -s dirspell 2>/dev/null || true     # Correct spelling errors during completion
shopt -s autocd 2>/dev/null || true       # Type directory name to cd into it

# ── 1. COLORS & EXPORTS (Rosé Pine) ──────────────────
if [ -r "$HOME/.config/kitty-setup/shell/colors.sh" ]; then
    . "$HOME/.config/kitty-setup/shell/colors.sh"
fi

# ── 2. FZF INTEGRATION ───────────────────────────────────────
if command -v fzf >/dev/null 2>&1; then
    # Prefer packaged scripts. Older distributions may only ship the generator.
    if [[ -r /usr/share/fzf/key-bindings.bash && -r /usr/share/fzf/completion.bash ]]; then
        source /usr/share/fzf/key-bindings.bash
        source /usr/share/fzf/completion.bash
    elif _fzf_init=$(fzf --bash 2>/dev/null); then
        eval "$_fzf_init"
    else
        for _fzf_kb in \
            "$HOME/.fzf/shell/key-bindings.bash" \
            /usr/share/fzf/shell/key-bindings.bash \
            /usr/share/fzf/key-bindings.bash \
            /usr/share/doc/fzf/examples/key-bindings.bash \
            /etc/profile.d/fzf.bash; do
            if [ -f "$_fzf_kb" ]; then
                source "$_fzf_kb"
                break
            fi
        done
        unset _fzf_kb

        for _fzf_comp in \
            "$HOME/.fzf/shell/completion.bash" \
            /usr/share/fzf/shell/completion.bash \
            /usr/share/fzf/completion.bash \
            /usr/share/doc/fzf/examples/completion.bash; do
            if [ -f "$_fzf_comp" ]; then
                source "$_fzf_comp"
                break
            fi
        done
        unset _fzf_comp
    fi
    unset _fzf_init
fi

# ── 3. ZOXIDE INTEGRATION ────────────────────────────────────
if command -v zoxide >/dev/null 2>&1; then
    eval "$(zoxide init bash)"
fi

# ── 4. STARSHIP PROMPT ───────────────────────────────────────
if command -v starship >/dev/null 2>&1; then
    eval "$(starship init bash --print-full-init)"
fi

# ── 5. ALIASES & CUTTING-EDGE CLI TOOLS ──────────────────────

# Shared aliases and Fastfetch layout helper (also used by Zsh).
if [ -r "$HOME/.config/kitty-setup/shell/common.sh" ]; then
    . "$HOME/.config/kitty-setup/shell/common.sh"
fi
alias reload='source ~/.bashrc'
command -v helix >/dev/null 2>&1 && alias hx='helix'
[[ -s /etc/grc.bashrc ]] && source /etc/grc.bashrc
alias ffw='command fastfetch --watch 1'

# ── 6. INTERACTIVE COMMAND SEARCH & INSTALL HELPERS ─────────
_kitty_setup_alias_rows() {
    local aname aval
    for aname in "${!BASH_ALIASES[@]}"; do
        aval=${BASH_ALIASES[$aname]}
        printf "%-12s | %-16s | alias %s\n" "Custom Alias" "$aname" "${aval//$'\n'/ }"
    done
}

_kitty_setup_insert() {
    READLINE_LINE="$1"
    READLINE_POINT=${#READLINE_LINE}
}

bind -x '"\es": search-cmds' 2>/dev/null || true  # Alt+S shortcut
bind -x '"\eS": search-cmds' 2>/dev/null || true

bind -x '"\ep": kitty-project' 2>/dev/null || true

# User specific aliases and functions in .bashrc.d
if [ -d ~/.bashrc.d ]; then
    for rc in ~/.bashrc.d/*; do
        if [ -f "$rc" ]; then
            . "$rc"
        fi
    done
fi
# ── Smart Auto-run Fastfetch on Shell Launch ──
if [[ $- == *i* ]] && [[ -t 1 ]] && [[ "$TERM" != "dumb" ]] && command -v fastfetch >/dev/null 2>&1; then
    if [[ -z "$TMUX" ]]; then
        typeset -f _kitty_setup_fastfetch_startup >/dev/null && _kitty_setup_fastfetch_startup
    fi
fi
# Generated for envman. Do not edit.
[ -s "$HOME/.config/envman/load.sh" ] && source "$HOME/.config/envman/load.sh"



export PATH=$PATH:$HOME/go/bin

# Preserve the optional SLSsteam command path when it is installed.
if [ -d "$HOME/.local/share/SLSsteam/path" ]; then
    export PATH="$HOME/.local/share/SLSsteam/path:$PATH"
fi
