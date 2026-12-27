# Shared interactive aliases and Fastfetch layout selection for Bash and Zsh.
# This file is installed at ~/.config/kitty-setup/shell/common.sh.

# Claude Code handles wheel events itself in fullscreen mode.
export CLAUDE_CODE_SCROLL_SPEED="${CLAUDE_CODE_SCROLL_SPEED:-3}"

# Fedora calls this executable fdfind.
if ! command -v fd >/dev/null 2>&1 && command -v fdfind >/dev/null 2>&1; then
    alias fd='fdfind'
fi

if command -v eza >/dev/null 2>&1; then
    alias ls='eza --icons --group-directories-first'
    alias ll='eza -lh --icons --group-directories-first --git'
    alias la='eza -lah --icons --group-directories-first --git'
    # Clear the old shortcuts when reloading an existing terminal.
    unalias lt lta 2>/dev/null || :
    tree() {
        local depth=2 arg
        for arg in "$@"; do
            case "$arg" in
                -a|--all) depth=3 ;;
                --) break ;;
            esac
        done
        if [ "$#" -eq 0 ] || { [ "$#" -eq 1 ] && [ "$depth" -eq 3 ]; }; then
            set -- "$@" .
        fi
        command eza --tree --level="$depth" --icons=always "$@"
    }
else
    alias ll='ls -lah --color=auto'
    alias la='ls -A --color=auto'
fi

# Arch ships the Zed launcher as zeditor.
if ! command -v zed >/dev/null 2>&1 && command -v zeditor >/dev/null 2>&1; then
    alias zed='zeditor'
fi

alias ..='cd ..'
alias ...='cd ../..'
alias cls='clear'
alias path='echo $PATH | tr ":" "\n"'

if command -v bat >/dev/null 2>&1; then
    alias cat='bat -pp'
    alias catp='bat'
    export MANPAGER="sh -c 'col -bx | bat -l man -p'"
    export MANROFFOPT='-c'
fi

alias grep='grep --color=auto'
alias diff='diff --color=auto'
alias ip='ip -color=auto'
command -v onefetch >/dev/null 2>&1 && alias of='onefetch'

if command -v nvim >/dev/null 2>&1; then
    alias v='nvim'
    alias vim='nvim'
    export EDITOR='nvim'
    export VISUAL='nvim'
fi

alias fastfetch='command fastfetch'

_kitty_setup_fastfetch() {
    if [ "$#" -gt 0 ]; then
        command fastfetch "$@"
        return
    fi

    local _kitty_setup_cols _kitty_setup_profile _kitty_setup_dir
    _kitty_setup_cols=${COLUMNS:-80}
    case "$_kitty_setup_cols" in
        ''|*[!0-9]*) _kitty_setup_cols=80 ;;
    esac
    _kitty_setup_dir="${XDG_CONFIG_HOME:-$HOME/.config}/fastfetch"
    if [ "$_kitty_setup_cols" -ge 110 ]; then
        _kitty_setup_profile=config.jsonc
    elif [ "$_kitty_setup_cols" -ge 60 ]; then
        _kitty_setup_profile=config-compact.jsonc
    else
        _kitty_setup_profile=config-minimal.jsonc
    fi
    command fastfetch --config "$_kitty_setup_dir/$_kitty_setup_profile"

}

alias ff='_kitty_setup_fastfetch'

if [ "${TERM:-}" = 'xterm-kitty' ] || [ -n "${KITTY_PID:-}" ]; then
    alias icat='kitten icat'
    alias img='kitten icat --align=left'
    alias imgfit='kitten icat --place=80x24@0x0'
    alias kssh='kitten ssh'
    alias kdiff='kitten diff'
    alias ktheme='kitten themes'
    alias themes='kitten themes'
    alias kunicode='kitten unicode_input'
    alias kshow='kitten show_key'
    alias kgrep='kitten hyperlinked_grep'
    alias kclip='kitten clipboard'
fi

alias gs='git status'
alias ga='git add'
alias gc='git commit'
alias gp='git push'
alias gl='git log --oneline --graph --decorate --all'
alias gd='git diff'
alias gco='git checkout'
alias gb='git branch'

alias dps='docker ps'
alias dpsa='docker ps -a'
alias di='docker images'
alias dex='docker exec -it'
alias dlog='docker logs -f'
alias dc='docker compose'

if command -v kubectl >/dev/null 2>&1; then
    alias k='kubectl'
    alias kgp='kubectl get pods'
    alias kgs='kubectl get svc'
    alias kdp='kubectl describe pod'
    alias kl='kubectl logs -f'
fi

alias sc='sudo systemctl'
alias scs='systemctl status'
alias scu='systemctl --user'
alias jc='journalctl -xe'
alias cmatrix='cmatrix -C green'

# A short greeting, once per shell; sourcing the rc file does not repeat it.
_kitty_setup_fastfetch_startup() {
    [ "${KITTY_SETUP_FASTFETCH:-1}" != 0 ] || return 0
    [ "${_KITTY_SETUP_FETCH_SHOWN:-0}" != 1 ] || return 0
    command -v fastfetch >/dev/null 2>&1 || return 0
    _KITTY_SETUP_FETCH_SHOWN=1
    _kitty_setup_fastfetch
}

# Older installations defined dev as an alias. Allow an in-place shell reload.
unalias dev 2>/dev/null || :
dev() {
    if [ "$#" -eq 0 ]; then
        kitty-project .
    else
        kitty-project "$@"
    fi
}

install-tools() {
    bash "$HOME/.config/kitty-setup/shell/install-tools.bash" "$@"
}
alias check-tools='install-tools'

search-cmds() {
    local query="${1:-}"
    local selected
    selected=$(
        {
            # Git category
            printf "%-12s | %-16s | %s\n" "Git" "gs" "git status — Check modified and untracked files"
            printf "%-12s | %-16s | %s\n" "Git" "ga" "git add — Stage changes for commit"
            printf "%-12s | %-16s | %s\n" "Git" "gc" "git commit — Record changes to repository"
            printf "%-12s | %-16s | %s\n" "Git" "gp" "git push — Push commits to remote repo"
            printf "%-12s | %-16s | %s\n" "Git" "gl" "git log --graph --oneline — Visual commit history tree"
            printf "%-12s | %-16s | %s\n" "Git" "gd" "git diff — Inspect unstaged code differences"
            printf "%-12s | %-16s | %s\n" "Git" "gco" "git checkout / switch branch"
            printf "%-12s | %-16s | %s\n" "Git" "gb" "git branch — List or manage branches"

            # File & Navigation category
            printf "%-12s | %-16s | %s\n" "Files" "ls / ll / la" "eza / ls — Modern file listing with icons & permissions"
            printf "%-12s | %-16s | %s\n" "Files" "tree" "Show two levels of a folder with icons"
            printf "%-12s | %-16s | %s\n" "Files" "tree -a" "Show three levels, including hidden files"
            command -v yazi >/dev/null && printf "%-12s | %-16s | %s\n" "Files" "yazi" "Browse files in the terminal"
            command -v zed >/dev/null && printf "%-12s | %-16s | %s\n" "Files" "zed <file>" "Open a file or project in Zed"
            printf "%-12s | %-16s | %s\n" "Files" "catp <file>" "bat — View file contents with syntax highlighting"
            printf "%-12s | %-16s | %s\n" "Files" "z <folder>" "zoxide — Jump instantly to any directory by frecency"
            printf "%-12s | %-16s | %s\n" "Files" ".." "cd .. — Move up one directory level"
            printf "%-12s | %-16s | %s\n" "Files" "..." "cd ../.. — Move up two directory levels"
            printf "%-12s | %-16s | %s\n" "Files" "cls" "clear — Clear terminal screen"
            printf "%-12s | %-16s | %s\n" "Files" "reload" "Reload shell configuration"
            printf "%-12s | %-16s | %s\n" "Files" "path" "Print system PATH formatted on separate lines"

            printf "%-12s | %-16s | %s\n" "Files" "dev <folder>" "Open a Kitty workspace in a directory"
            printf "%-12s | %-16s | %s\n" "Files" "kitty-project" "Choose a Git project and open a workspace"
            printf "%-12s | %-16s | %s\n" "Kitty UI" "Alt+P" "Shell: Choose a project"

            # Search & Discovery category
            printf "%-12s | %-16s | %s\n" "Search" "rg <query>" "ripgrep — Ultra-fast regex search across files"
            printf "%-12s | %-16s | %s\n" "Search" "fd <name>" "fd-find — Fast, case-insensitive file/folder finder"
            printf "%-12s | %-16s | %s\n" "Search" "fzf" "fzf — Fuzzy finder (Ctrl+T for files, Ctrl+R for history)"
            printf "%-12s | %-16s | %s\n" "Search" "tldr <cmd>" "tealdeer — Practical command cheat sheet with examples"
            printf "%-12s | %-16s | %s\n" "Search" "apropos <word>" "Search manual page descriptions for keywords"

            # Docker category
            printf "%-12s | %-16s | %s\n" "Docker" "dps" "docker ps — List running containers"
            printf "%-12s | %-16s | %s\n" "Docker" "dpsa" "docker ps -a — List all containers"
            printf "%-12s | %-16s | %s\n" "Docker" "di" "docker images — List local container images"
            printf "%-12s | %-16s | %s\n" "Docker" "dex <c> sh" "docker exec -it — Open interactive shell in container"
            printf "%-12s | %-16s | %s\n" "Docker" "dlog <c>" "docker logs -f — Stream container log output"
            printf "%-12s | %-16s | %s\n" "Docker" "dc" "docker compose — Multi-container Docker management"

            # Kubernetes category
            printf "%-12s | %-16s | %s\n" "Kubernetes" "k" "kubectl — Kubernetes CLI client"
            printf "%-12s | %-16s | %s\n" "Kubernetes" "kgp" "kubectl get pods — List running pods"
            printf "%-12s | %-16s | %s\n" "Kubernetes" "kgs" "kubectl get svc — List cluster services"
            printf "%-12s | %-16s | %s\n" "Kubernetes" "kdp <pod>" "kubectl describe pod — Show detailed pod health"
            printf "%-12s | %-16s | %s\n" "Kubernetes" "kl <pod>" "kubectl logs -f — Stream pod logs"

            # System category
            command -v nvtop >/dev/null && printf "%-12s | %-16s | %s\n" "System" "nvtop" "Monitor AMD and NVIDIA GPU usage"
            printf "%-12s | %-16s | %s\n" "System" "btop" "btop — Interactive CPU, GPU, memory, disk & process monitor"
            printf "%-12s | %-16s | %s\n" "System" "sc <svc>" "sudo systemctl — Manage systemd system services"
            printf "%-12s | %-16s | %s\n" "System" "scs <svc>" "systemctl status — Check service status"
            printf "%-12s | %-16s | %s\n" "System" "scu <svc>" "systemctl --user — Manage user-level services"
            printf "%-12s | %-16s | %s\n" "System" "jc" "journalctl -xe — View system logs with explanations"
            printf "%-12s | %-16s | %s\n" "System" "install-tools" "install-tools — Audit and install modern CLI suite (pacman/dnf)"

            # Kitty shortcuts
            printf "%-12s | %-16s | %s\n" "Kitty UI" "Ctrl+Shift+Enter" "Kitty: Split window horizontally"
            printf "%-12s | %-16s | %s\n" "Kitty UI" "Ctrl+Shift+-" "Kitty: Split window vertically"
            printf "%-12s | %-16s | %s\n" "Kitty UI" "Ctrl+Shift+H/J/K/L" "Kitty: Navigate window panes (vim-style)"
            printf "%-12s | %-16s | %s\n" "Kitty UI" "Ctrl+Shift+Z" "Kitty: Zoom/Maximize current pane (toggle stack)"
            printf "%-12s | %-16s | %s\n" "Kitty UI" "Ctrl+Shift+T" "Kitty: Open new tab in current working directory"
            printf "%-12s | %-16s | %s\n" "Kitty UI" "Ctrl+Shift+Alt+T" "Kitty: Rename the current tab"
            printf "%-12s | %-16s | %s\n" "Kitty UI" "Ctrl+Shift+F10" "Kitty: Open the theme switcher"
            printf "%-12s | %-16s | %s\n" "Kitty UI" "Ctrl+Shift+W" "Kitty: Close active tab"
            printf "%-12s | %-16s | %s\n" "Kitty UI" "Ctrl+Shift+P > F" "Kitty: Hint picker to select and copy file paths"
            printf "%-12s | %-16s | %s\n" "Kitty UI" "Alt+S" "Shell: Open interactive Command Search & Cheat Sheet"

            _kitty_setup_alias_rows
        } | sort -u | fzf \
            --query="$query" \
            --delimiter=' \| ' \
            --with-nth=1,2,3 \
            --header="📂 [CATEGORY]       COMMAND / SHORTCUT | DESCRIPTION (Enter to Paste, Esc to Exit)" \
            --prompt="🔎 Search > " \
            --preview='printf "\033[1;36mCategory:\033[0m %s\n\033[1;32mCommand:\033[0m  %s\n\033[1;33mDetail:\033[0m   %s\n\n\033[1;35mQuick Example / Help:\033[0m\n" {1} {2} {3}
                tldr {2} 2>/dev/null || which {2} 2>/dev/null || printf "Shell builtin / alias: %s\n" {2}' \
            --preview-window=right:48%:wrap
    )

    [[ -n "$selected" ]] || return 0
    if [[ "$selected" == "Kitty UI "* ]]; then
        printf '\n\033[1;36mKitty Shortcut:\033[0m %s\n' "$selected"
        return 0
    fi

    # Keep flags such as -a, but omit placeholders and alternative commands.
    local cmd=${selected#* | }
    cmd=${cmd%% | *}
    cmd=${cmd%%  *}
    cmd=${cmd%% / *}
    cmd=${cmd%% <*}
    _kitty_setup_insert "$cmd"
}
alias scmd='search-cmds'
alias help-cmds='search-cmds'
