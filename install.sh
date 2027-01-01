#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
TIMESTAMP="$(date +%Y%m%d_%H%M%S_%N)"

AUTO_YES=false
DOLPHIN=false
ALL=false
ICONS_ONLY=false
DRY_RUN=false
for arg in "$@"; do
    case "$arg" in
        -y|--yes) AUTO_YES=true ;;
        --dolphin) DOLPHIN=true ;;
        --icons-only) ICONS_ONLY=true ;;
        --all) ALL=true; DOLPHIN=true ;;
        -n|--dry-run) DRY_RUN=true ;;
        -h|--help)
            cat <<EOF
Yoru Dotfiles Installer

Usage: ./install.sh [options]

Options:
  -n, --dry-run  Preview changes without installing or modifying files
  -y, --yes    Proceed without interactive confirmation prompts
      --icons-only  Sync Yoru Line and refresh Plasma without changing the selected theme
      --all      Set up the dotfiles and apply Yoru Line and Yoru Dolphin
      --dolphin  Also build and apply the optional KDE Dolphin theme
  -h, --help   Show this help message
EOF
            exit 0
            ;;
        *)
            echo "Unknown option: $arg" >&2
            echo "Usage: ./install.sh [-n|--dry-run] [-y|--yes] [--icons-only|--dolphin|--all]" >&2
            exit 2
            ;;
    esac
done

if "$ICONS_ONLY" && "$DOLPHIN"; then
    echo "Use --icons-only on its own or select --dolphin or --all." >&2
    exit 2
fi

if (( EUID == 0 )); then
    echo "Run ./install.sh as your normal user. Package installation will request sudo." >&2
    exit 1
fi
TARGET_USER="$(id -un)"
TARGET_HOME="${HOME:?HOME is not set}"
source "$SCRIPT_DIR/shell/install-state.sh"

USER_BIN="$TARGET_HOME/.local/bin"
BACKUP_DIR="$TARGET_HOME/.config/kitty-setup-backups/$TIMESTAMP"

info() { printf '\033[1;36m›\033[0m %s\n' "$*"; }
success() { printf '\033[1;32m✓\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m!\033[0m %s\n' "$*" >&2; }
fail() { printf '\033[1;31m✗\033[0m %s\n' "$*" >&2; exit 1; }

confirm_action() {
    local prompt_msg="$1"
    local default_yes="${2:-true}"
    if "$DRY_RUN"; then
        info "Would ask: $prompt_msg"
        return 1
    fi
    if "$AUTO_YES"; then
        return 0
    fi
    if [[ ! -t 0 ]]; then
        return 1
    fi
    local choice
    if "$default_yes"; then
        read -r -p "$(printf '\033[1;33m? %s [Y/n]: \033[0m' "$prompt_msg")" choice
        [[ -z "$choice" || "$choice" =~ ^[Yy]$ ]]
    else
        read -r -p "$(printf '\033[1;33m? %s [y/N]: \033[0m' "$prompt_msg")" choice
        [[ "$choice" =~ ^[Yy]$ ]]
    fi
}

as_root() {
    command -v sudo >/dev/null || fail "Install sudo to allow package installation."
    sudo "$@"
}

deploy() {
    local src="$1" dst="$2" mode="${3:-0644}"
    [[ -f "$src" ]] || return 0

    if [[ -L "$dst" ]]; then
        warn "Keeping existing symlink: $dst"
        return 0
    fi
    if [[ -f "$dst" ]] && cmp -s "$src" "$dst"; then
        if [[ "$mode" == 0755 && ! -x "$dst" ]]; then
            if "$DRY_RUN"; then info "Would make executable: $dst"; return 0; fi
            chmod 0755 -- "$dst"
        fi
        return 0
    fi
    if "$DRY_RUN"; then
        if [[ -e "$dst" ]]; then
            info "Would back up and replace: $dst"
        else
            info "Would install: $dst"
        fi
        return 0
    fi
    mkdir -p -- "${dst%/*}"
    if [[ -e "$dst" ]]; then
        local backup="$BACKUP_DIR/${dst#"$TARGET_HOME"/}"
        mkdir -p "$(dirname "$backup")"
        cp -a -- "$dst" "$backup"
        info "Backed up existing file to $backup"
    fi
    install -T -m "$mode" -- "$src" "$dst"
    local record="$STATE_ROOT/files/${dst#"$TARGET_HOME"/}"
    mkdir -p -- "$(dirname "$record")"
    sha256sum < "$src" > "$record.new"
    mv -T -- "$record.new" "$record"
}

# ── Detect distribution & package manager ────────────────────────────────────
DISTRO=""
PM=""

has_pacman=false
has_dnf=false
command -v pacman >/dev/null 2>&1 && has_pacman=true
command -v dnf >/dev/null 2>&1 && has_dnf=true

if "$has_pacman" && "$has_dnf"; then
    info "Both pacman and dnf package managers detected."
    os_id=""
    if [[ -f /etc/os-release ]]; then
        os_id="$(. /etc/os-release 2>/dev/null && echo "${ID_LIKE:-$ID}")"
    fi
    if [[ "$os_id" =~ (arch|manjaro|endeavouros) ]]; then
        DISTRO="arch"
        PM="pacman"
    elif [[ "$os_id" =~ (fedora|rhel|centos) ]]; then
        DISTRO="fedora"
        PM="dnf"
    else
        if confirm_action "Use pacman (Arch) instead of dnf (Fedora)?" true; then
            DISTRO="arch"
            PM="pacman"
        else
            DISTRO="fedora"
            PM="dnf"
        fi
    fi
elif "$has_pacman"; then
    DISTRO="arch"
    PM="pacman"
elif "$has_dnf"; then
    DISTRO="fedora"
    PM="dnf"
else
    fail "Unsupported system. This installer supports Arch (pacman) and Fedora (dnf)."
fi

# The backup and uninstall manifests only track paths relative to HOME.
data_home="$TARGET_HOME/.local/share"
if [[ -n "${XDG_DATA_HOME:-}" ]]; then
    data_home=$(realpath -m -- "$XDG_DATA_HOME")
fi
if [[ "$data_home" != "$TARGET_HOME/"* ]]; then
    fail "XDG_DATA_HOME must be inside HOME for managed installation."
fi

printf '\nYoru Dotfiles for %s (%s via %s)\n\n' "$TARGET_USER" "$DISTRO" "$PM"

if "$DRY_RUN"; then
    info "Dry run. No changes will be made."
elif ! confirm_action "Proceed with setup for user '$TARGET_USER' using $PM?" true; then
    info "Installation aborted by user."
    exit 0
else
    lock_install_state
fi

sync_icons() {
    # Keep the global selection opt-in. Resolve the theme's local aliases so
    # installing from a checkout with symlinks also produces a complete copy.
    local file rel icon_source="$SCRIPT_DIR/icons/$ICON_THEME"
    if "$DRY_RUN"; then
        info "Would sync icon theme: Yoru Line ($ICON_THEME)"
    else
        while IFS= read -r -d '' file; do
            if [[ -L "$file" && "$(realpath -- "$file")" != "$icon_source/"* ]]; then
                fail "Icon alias points outside the theme: $file"
            fi
            rel="${file#"$icon_source/"}"
            deploy "$file" "$data_home/icons/$ICON_THEME/$rel"
        done < <(find "$icon_source" \( -type f -o -type l \) -print0)
    fi
}

refresh_icons() {
    if command -v gtk-update-icon-cache >/dev/null 2>&1; then
        gtk-update-icon-cache -f -t "$data_home/icons/$ICON_THEME" || warn "Could not refresh GTK icons."
    fi
    if [[ -n "${DBUS_SESSION_BUS_ADDRESS:-}" ]] && command -v busctl >/dev/null 2>&1 &&
        command -v kreadconfig6 >/dev/null 2>&1 && [[ "$(kreadconfig6 "${ICON_KEY[@]}")" == "$ICON_THEME" ]]; then
        python3 "$SCRIPT_DIR/shell/refresh-icons.py" || warn "Could not refresh desktop icons. Press F5 on the desktop."
    fi
}

if "$ICONS_ONLY"; then
    sync_icons
    if ! "$DRY_RUN"; then refresh_icons; fi
    exit 0
fi
if ! "$DRY_RUN"; then mkdir -p "$USER_BIN"; fi

export PATH="$USER_BIN:$PATH"

info "Checking packages via $PM package manager"
if [[ "$PM" == "pacman" ]]; then
    packages=(kitty zsh fzf zoxide fontconfig curl git bat eza ripgrep fd yazi btop nvtop amdgpu_top tealdeer git-delta cmatrix neovim helix gcc make tar unzip fastfetch tmux lazygit starship ttf-jetbrains-mono-nerd pacman-contrib grc onefetch lolcat python)
    if "$DOLPHIN"; then
        packages+=(dolphin breeze breeze-icons pkgconf qt6-base kio kconfig kcoreaddons ki18n)
    fi
    missing_packages=()
    for pkg in "${packages[@]}"; do
        if [[ "$pkg" == amdgpu_top && -x "$TARGET_HOME/.local/lib/kitty-setup/amdgpu_top" ]]; then
            info "Using the user-local amdgpu_top binary."
            continue
        fi
        if ! pacman -Q "$pkg" >/dev/null 2>&1; then
            missing_packages+=("$pkg")
        fi
    done

    if [[ ${#missing_packages[@]} -gt 0 ]]; then
        info "Missing pacman package(s): ${missing_packages[*]}"
        if confirm_action "Install ${#missing_packages[@]} missing package(s) via sudo pacman?" true; then
            as_root pacman -S --needed --noconfirm "${missing_packages[@]}"
            success "Packages installed successfully."
        else
            warn "Skipping pacman package installation."
        fi
    else
        success "All required Arch tools are available."
    fi

    # cbonsai is only available in the AUR
    if ! command -v cbonsai >/dev/null 2>&1; then
        if command -v yay >/dev/null 2>&1; then
            if confirm_action "Install optional cbonsai from AUR via yay?" true; then
                yay -S --needed --noconfirm cbonsai || warn "Could not install optional cbonsai from AUR."
            fi
        elif command -v paru >/dev/null 2>&1; then
            if confirm_action "Install optional cbonsai from AUR via paru?" true; then
                paru -S --needed --noconfirm cbonsai || warn "Could not install optional cbonsai from AUR."
            fi
        else
            warn "cbonsai is AUR-only. Install an AUR helper (yay/paru) or build it manually."
        fi
    fi
elif [[ "$PM" == "dnf" ]]; then
    packages=(kitty zsh util-linux-user fzf zoxide fontconfig curl git bat eza ripgrep fd-find btop tealdeer git-delta cmatrix neovim helix gcc make tar unzip fastfetch tmux grc lolcat python3 jetbrains-mono-nf-fonts)
    if "$DOLPHIN"; then
        packages+=(dolphin plasma-breeze-qt6 gcc-c++ pkgconf-pkg-config qt6-qtbase-devel
                   kf6-kio-devel kf6-ki18n-devel kf6-kcoreaddons-devel kf6-kconfig)
    fi
    missing_packages=()
    for pkg in "${packages[@]}"; do
        if ! rpm -q "$pkg" >/dev/null 2>&1; then
            missing_packages+=("$pkg")
        fi
    done

    if [[ ${#missing_packages[@]} -gt 0 ]]; then
        info "Missing dnf package(s): ${missing_packages[*]}"
        if confirm_action "Install ${#missing_packages[@]} missing package(s) via sudo dnf?" true; then
            as_root dnf install -y "${missing_packages[@]}"
            success "Packages installed successfully."
        else
            warn "Skipping dnf package installation."
        fi
    else
        success "All required dnf packages are already installed."
    fi

    # Keep this optional tool out of the required package transaction: it may
    # not be available in the enabled Fedora repositories.
    if ! command -v cbonsai >/dev/null 2>&1; then
        info "Optional cbonsai was skipped; it is not required for the setup."
    fi

    # These optional tools are provided by Fedora COPR repositories.
    if ! command -v lazygit >/dev/null 2>&1; then
        if confirm_action "Enable COPR and install lazygit via dnf?" true; then
            as_root dnf copr enable -y dejan/lazygit >/dev/null 2>&1 && as_root dnf install -y lazygit || warn "Could not install optional lazygit."
        fi
    fi
fi

if ! command -v starship >/dev/null 2>&1 && [[ ! -x "$USER_BIN/starship" ]]; then
    if confirm_action "Install Starship prompt binary to $USER_BIN?" true; then
        info "Installing Starship"
        bash -c 'curl -fsSL https://starship.rs/install.sh | sh -s -- --bin-dir "$1" --yes' _ "$USER_BIN"
    fi
fi

if "$DOLPHIN" && ! "$DRY_RUN"; then
    python3 "$SCRIPT_DIR/dolphin/install.py" --fetch-only
fi

info "Installing Zsh plugins"
plugins=(
    "zsh-autosuggestions https://github.com/zsh-users/zsh-autosuggestions"
    "zsh-syntax-highlighting https://github.com/zsh-users/zsh-syntax-highlighting"
    "zsh-completions https://github.com/zsh-users/zsh-completions"
    "zsh-history-substring-search https://github.com/zsh-users/zsh-history-substring-search"
    "zsh-you-should-use https://github.com/MichaelAquilina/zsh-you-should-use"
    "fzf-tab https://github.com/Aloxaf/fzf-tab"
)
for plugin in "${plugins[@]}"; do
    name="${plugin%% *}"
    url="${plugin#* }"
    plugin_dir="$TARGET_HOME/.zsh/$name"
    if [[ ! -d "$plugin_dir" ]]; then
        if "$DRY_RUN"; then info "Would clone: $name"; continue; fi
        mkdir -p "$(dirname "$plugin_dir")"
        git clone --depth 1 "$url" "$plugin_dir" || warn "Could not download $name."
    fi
done

info "Installing Kitty, shell, and application configs"
while IFS= read -r -d '' file; do
    rel="${file#"$SCRIPT_DIR/kitty/"}"
    deploy "$file" "$TARGET_HOME/.config/kitty/$rel"
done < <(find "$SCRIPT_DIR/kitty" -type f ! -path '*/backup-*' ! -path '*/__pycache__/*' -print0)

sync_icons

if "$DOLPHIN"; then
    dolphin_args=()
    if "$DRY_RUN"; then dolphin_args+=(--dry-run); fi
    dolphin_record="${XDG_STATE_HOME:-$TARGET_HOME/.local/state}/yoru-dolphin/installed.json"
    new_dolphin=false
    if [[ ! -f "$dolphin_record" ]]; then new_dolphin=true; fi
    python3 "$SCRIPT_DIR/dolphin/install.py" "${dolphin_args[@]}"
    if "$ALL" && ! "$DRY_RUN" && "$new_dolphin"; then
        touch "$STATE_ROOT/dolphin"
    fi
fi

if "$ALL"; then
    if "$DRY_RUN"; then
        info "Would select Yoru Line as the KDE icon theme."
    else
        configure_icons install
    fi
fi
if ! "$DRY_RUN"; then
    if command -v kbuildsycoca6 >/dev/null 2>&1; then
        kbuildsycoca6 --noincremental >/dev/null 2>&1 || warn "Could not refresh KDE's cache."
    fi
    refresh_icons
fi

deploy "$SCRIPT_DIR/lib/yoru/project_picker.py" "$TARGET_HOME/.local/lib/yoru/project_picker.py"
deploy "$SCRIPT_DIR/lib/yoru/command_picker.py" "$TARGET_HOME/.local/lib/yoru/command_picker.py"
deploy "$SCRIPT_DIR/lib/yoru/file_picker.py" "$TARGET_HOME/.local/lib/yoru/file_picker.py"
if [[ "$DISTRO" == arch ]]; then
    deploy "$SCRIPT_DIR/lib/yoru/update_ui.py" "$TARGET_HOME/.local/lib/yoru/update_ui.py"
fi
for file in "$SCRIPT_DIR"/bin/*; do
    [[ -f "$file" ]] || continue
    name="${file##*/}"
    if [[ "$DISTRO" == "fedora" && ( "$name" == update || "$name" == check-updates ) ]]; then
        info "Skipping Arch-only command: $name"
        continue
    fi
    deploy "$file" "$USER_BIN/$name" 0755
done

deploy "$SCRIPT_DIR/starship.toml" "$TARGET_HOME/.config/starship.toml"
deploy "$SCRIPT_DIR/terminal.conf" "$TARGET_HOME/.config/environment.d/terminal.conf"
deploy "$SCRIPT_DIR/opencode/cli.json" "$TARGET_HOME/.config/opencode/cli.json"
deploy "$SCRIPT_DIR/yazi/theme.toml" "$TARGET_HOME/.config/yazi/theme.toml"
# Only upgrade Lazygit when the previous installed copy is still untouched.
lazygit_config="$TARGET_HOME/.config/lazygit/config.yml"
lazygit_record="$STATE_ROOT/files/.config/lazygit/config.yml"
if [[ ! -e "$TARGET_HOME/.config/lazygit/config.yaml" ]] &&
    { [[ ! -e "$lazygit_config" ]] ||
      [[ -f "$lazygit_config" && ! -L "$lazygit_config" && -f "$lazygit_record" &&
         "$(sha256sum < "$lazygit_config")" == "$(cat "$lazygit_record")" ]]; }; then
    deploy "$SCRIPT_DIR/lazygit/config.yml" "$lazygit_config"
fi
deploy "$SCRIPT_DIR/claude/themes/kaze-nocturne.json" "$TARGET_HOME/.claude/themes/kaze-nocturne.json"
deploy "$SCRIPT_DIR/bat/themes/rose-pine.tmTheme" "$TARGET_HOME/.codex/themes/kaze-nocturne.tmTheme"
if command -v codex >/dev/null || [[ -f "$TARGET_HOME/.codex/config.toml" ]]; then
    action=install
    if "$DRY_RUN"; then action=preview; fi
    python3 "$SCRIPT_DIR/codex/scroll.py" "$action" "$TARGET_HOME" "$STATE_ROOT" "$BACKUP_DIR" ||
        warn "Keeping existing Codex preferences."
fi
if [[ -d "$SCRIPT_DIR/bat" ]]; then
    while IFS= read -r -d '' file; do
        rel="${file#"$SCRIPT_DIR/bat/"}"
        deploy "$file" "$TARGET_HOME/.config/bat/$rel"
    done < <(find "$SCRIPT_DIR/bat" -type f -print0)
    if ! "$DRY_RUN" && command -v bat >/dev/null 2>&1; then
        bat cache --build >/dev/null 2>&1 || warn "Could not rebuild bat theme cache."
    fi
fi
for file in colors.sh common.sh install-tools.bash; do
    deploy "$SCRIPT_DIR/shell/$file" "$TARGET_HOME/.config/kitty-setup/shell/$file"
done
deploy "$SCRIPT_DIR/.zshrc" "$TARGET_HOME/.zshrc"
deploy "$SCRIPT_DIR/.bashrc" "$TARGET_HOME/.bashrc"
deploy "$SCRIPT_DIR/.bash_profile" "$TARGET_HOME/.bash_profile"
deploy "$SCRIPT_DIR/grc/conf.dockerps" "$TARGET_HOME/.config/grc/conf.dockerps"

# Deploy git/delta settings to a separate file and include it so ~/.gitconfig
# (user.name, user.email, aliases, etc.) is never overwritten.
if [[ -f "$SCRIPT_DIR/.gitconfig" ]]; then
    git_include_target="$TARGET_HOME/.config/git/kitty-setup.gitconfig"
    git_include_path="~/.config/git/kitty-setup.gitconfig"
    user_gitconfig="$TARGET_HOME/.gitconfig"
    deploy "$SCRIPT_DIR/.gitconfig" "$git_include_target"
    if [[ -L "$user_gitconfig" ]]; then
        warn "Keeping existing symlink: $user_gitconfig (add [include] path = $git_include_path manually if needed)"
    elif ! git config --file "$user_gitconfig" --get-all include.path 2>/dev/null | grep -qxF "$git_include_path"; then
        if "$DRY_RUN"; then
            info "Would link delta config in $user_gitconfig"
        else
            git config --file "$user_gitconfig" --add include.path "$git_include_path"
            touch "$STATE_ROOT/git-include"
            info "Linked delta config in $user_gitconfig"
        fi
    fi
fi

deploy "$SCRIPT_DIR/.tmux.conf" "$TARGET_HOME/.tmux.conf"
deploy "$SCRIPT_DIR/fastfetch/config.jsonc" "$TARGET_HOME/.config/fastfetch/config.jsonc"
deploy "$SCRIPT_DIR/fastfetch/config-compact.jsonc" "$TARGET_HOME/.config/fastfetch/config-compact.jsonc"
deploy "$SCRIPT_DIR/fastfetch/config-minimal.jsonc" "$TARGET_HOME/.config/fastfetch/config-minimal.jsonc"
deploy "$SCRIPT_DIR/fastfetch/media.py" "$TARGET_HOME/.config/fastfetch/media.py"
deploy "$SCRIPT_DIR/fastfetch/arch.png" "$TARGET_HOME/.config/fastfetch/arch.png"
deploy "$SCRIPT_DIR/fastfetch/arch.txt" "$TARGET_HOME/.config/fastfetch/arch.txt"

if [[ -d "$SCRIPT_DIR/btop" ]]; then
    while IFS= read -r -d '' file; do
        rel="${file#"$SCRIPT_DIR/btop/"}"
        deploy "$file" "$TARGET_HOME/.config/btop/$rel"
    done < <(find "$SCRIPT_DIR/btop" -type f -print0)
fi

if [[ -d "$SCRIPT_DIR/nvim" ]]; then
    while IFS= read -r -d '' file; do
        rel="${file#"$SCRIPT_DIR/nvim/"}"
        deploy "$file" "$TARGET_HOME/.config/nvim/$rel"
    done < <(find "$SCRIPT_DIR/nvim" -type f -print0)
fi

if [[ -d "$SCRIPT_DIR/helix" ]]; then
    while IFS= read -r -d '' file; do
        rel="${file#"$SCRIPT_DIR/helix/"}"
        deploy "$file" "$TARGET_HOME/.config/helix/$rel"
    done < <(find "$SCRIPT_DIR/helix" -type f -print0)
fi

zsh_path="$(command -v zsh || true)"
login_shell="$(getent passwd "$TARGET_USER" | cut -d: -f7)"
if [[ -n "$zsh_path" && "$login_shell" != "$zsh_path" ]]; then
    if confirm_action "Set Zsh as default login shell for $TARGET_USER?" true; then
        info "Setting Zsh as the login shell"
        chsh -s "$zsh_path"
    fi
fi

if "$DRY_RUN"; then
    success "Dry run complete. No changes made."
    exit 0
fi
success "Yoru Dotfiles installed. Open Kitty or start a new shell to load the configs."
info "Backups of replaced config files are in $BACKUP_DIR (if any were needed)."
