#!/usr/bin/env bash
# Run only when requested, from either interactive shell.
install-tools() {
    local -A tool_packages=(
        ["kitty"]="kitty (GPU terminal emulator)"
        ["nvim"]="neovim (Modern IDE / editor)"
        ["zsh"]="zsh (Z shell)"
        ["eza"]="eza (Modern ls with icons)"
        ["bat"]="bat (Cat with syntax highlighting)"
        ["rg"]="ripgrep (Ultra-fast code search)"
        ["fd"]="fd (Fast user-friendly find)"
        ["fzf"]="fzf (Fuzzy finder)"
        ["zoxide"]="zoxide (Smart cd jump directory)"
        ["btop"]="btop (System resource monitor)"
        ["tldr"]="tealdeer (Fast tldr cheat sheets)"
        ["delta"]="git-delta (Syntax highlighted git diff)"
        ["cmatrix"]="cmatrix (Matrix falling code animation)"
        ["cbonsai"]="cbonsai (Animated bonsai growth)"
        ["fc-cache"]="fontconfig (Font management)"
        ["git"]="git (Version control)"
        ["curl"]="curl (HTTP transfer tool)"
        ["fastfetch"]="fastfetch (System information)"
        ["tmux"]="tmux (Terminal multiplexer)"
        ["lazygit"]="lazygit (Git TUI)"
        ["grc"]="grc (Generic CLI output colouriser)"
        ["onefetch"]="onefetch (Git repository summary)"
        ["lolcat"]="lolcat (Rainbow text output)"
    )

    if command -v pacman >/dev/null 2>&1; then
        tool_packages[yazi]="yazi (Terminal file manager)"
        tool_packages[nvtop]="nvtop (GPU monitor)"
    fi

    echo -e "\033[1;36m━━ Modern CLI Tools Status ━━\033[0m"
    local -a missing=()
    for cmd in "${!tool_packages[@]}"; do
        if command -v "$cmd" >/dev/null 2>&1; then
            printf " \033[32m✓\033[0m %-10s : %s\n" "$cmd" "${tool_packages[$cmd]}"
        else
            printf " \033[31m✗\033[0m %-10s : %s \033[33m(missing)\033[0m\n" "$cmd" "${tool_packages[$cmd]}"
            missing+=("$cmd")
        fi
    done

    if command -v starship >/dev/null 2>&1; then
        printf " \033[32m✓\033[0m %-10s : %s\n" "starship" "Starship prompt"
    else
        printf " \033[31m✗\033[0m %-10s : %s \033[33m(missing)\033[0m\n" "starship" "Starship prompt"
        missing+=("starship")
    fi

    echo ""
    if [ ${#missing[@]} -eq 0 ]; then
        echo -e "\033[1;32mAll cutting-edge tools are installed and ready!\033[0m"
        return 0
    fi

    # Detect package manager (pacman or dnf)
    local pm=""
    if command -v pacman >/dev/null 2>&1 && command -v dnf >/dev/null 2>&1; then
        local os_id=""
        [[ -f /etc/os-release ]] && os_id="$(. /etc/os-release 2>/dev/null && echo "${ID_LIKE:-$ID}")"
        if [[ "$os_id" =~ (arch|manjaro|endeavouros) ]]; then
            pm="pacman"
        elif [[ "$os_id" =~ (fedora|rhel|centos) ]]; then
            pm="dnf"
        else
            echo -e "\033[1;33mBoth pacman and dnf are available.\033[0m"
            read -r -p "Select package manager (1: pacman, 2: dnf) [1]: " pm_choice
            [[ "$pm_choice" == "2" || "$pm_choice" =~ ^[Dd]nf ]] && pm="dnf" || pm="pacman"
        fi
    elif command -v pacman >/dev/null 2>&1; then
        pm="pacman"
    elif command -v dnf >/dev/null 2>&1; then
        pm="dnf"
    fi

    if [ "$pm" = "pacman" ]; then
        local -a pkgs_to_install=()
        local need_aur_cbonsai=false
        for m in "${missing[@]}"; do
            case "$m" in
                nvim) pkgs_to_install+=("neovim") ;;
                rg) pkgs_to_install+=("ripgrep") ;;
                fd) pkgs_to_install+=("fd") ;;
                tldr) pkgs_to_install+=("tealdeer") ;;
                delta) pkgs_to_install+=("git-delta") ;;
                fc-cache|fontconfig) pkgs_to_install+=("fontconfig") ;;
                cbonsai) need_aur_cbonsai=true ;;
                starship) pkgs_to_install+=("starship") ;;
                *) pkgs_to_install+=("$m") ;;
            esac
        done

        echo -e "\033[1;33mDetected package manager:\033[0m pacman (Arch Linux)"
        if [ ${#pkgs_to_install[@]} -gt 0 ]; then
            echo -e "Missing package(s): \033[1m${pkgs_to_install[*]}\033[0m"
            read -r -p "$(printf '\033[1;33mInstall missing package(s) via sudo pacman? [y/N]: \033[0m')" confirm
            if [[ "$confirm" =~ ^[Yy]$ ]]; then
                echo -e "\033[1;36mExecuting: sudo pacman -S --needed ${pkgs_to_install[*]}\033[0m"
                sudo pacman -S --needed "${pkgs_to_install[@]}"
            else
                echo -e "\033[0;33mSkipped. You can manually install with:\033[0m"
                echo -e "  sudo pacman -S --needed ${pkgs_to_install[*]}"
            fi
        fi

        if "$need_aur_cbonsai"; then
            echo ""
            echo -e "\033[1;33mcbonsai is available from the AUR.\033[0m"
            if command -v yay >/dev/null 2>&1; then
                read -r -p "$(printf '\033[1;33mInstall cbonsai from AUR via yay? [y/N]: \033[0m')" confirm_aur
                if [[ "$confirm_aur" =~ ^[Yy]$ ]]; then
                    yay -S --needed cbonsai
                fi
            elif command -v paru >/dev/null 2>&1; then
                read -r -p "$(printf '\033[1;33mInstall cbonsai from AUR via paru? [y/N]: \033[0m')" confirm_aur
                if [[ "$confirm_aur" =~ ^[Yy]$ ]]; then
                    paru -S --needed cbonsai
                fi
            else
                echo -e "  Install an AUR helper (yay/paru) or build cbonsai manually."
            fi
        fi
    elif [ "$pm" = "dnf" ]; then
        local -a pkgs_to_install=()
        local need_copr_lazygit=false
        local need_starship_sh=false
        for m in "${missing[@]}"; do
            case "$m" in
                nvim) pkgs_to_install+=("neovim") ;;
                rg) pkgs_to_install+=("ripgrep") ;;
                fd) pkgs_to_install+=("fd-find") ;;
                tldr) pkgs_to_install+=("tealdeer") ;;
                delta) pkgs_to_install+=("git-delta") ;;
                fc-cache|fontconfig) pkgs_to_install+=("fontconfig") ;;
                cbonsai) pkgs_to_install+=("cbonsai") ;;
                lazygit) need_copr_lazygit=true ;;
                starship) need_starship_sh=true ;;
                *) pkgs_to_install+=("$m") ;;
            esac
        done

        echo -e "\033[1;33mDetected package manager:\033[0m dnf (Fedora)"
        if [ ${#pkgs_to_install[@]} -gt 0 ]; then
            echo -e "Missing package(s): \033[1m${pkgs_to_install[*]}\033[0m"
            read -r -p "$(printf '\033[1;33mInstall missing package(s) via sudo dnf? [y/N]: \033[0m')" confirm
            if [[ "$confirm" =~ ^[Yy]$ ]]; then
                echo -e "\033[1;36mExecuting: sudo dnf install -y ${pkgs_to_install[*]}\033[0m"
                sudo dnf install -y "${pkgs_to_install[@]}"
            else
                echo -e "\033[0;33mSkipped. You can manually install with:\033[0m"
                echo -e "  sudo dnf install -y ${pkgs_to_install[*]}"
            fi
        fi

        if "$need_copr_lazygit"; then
            echo ""
            echo -e "\033[1;33mlazygit is available via Fedora COPR (dejan/lazygit).\033[0m"
            read -r -p "$(printf '\033[1;33mEnable COPR and install lazygit? [y/N]: \033[0m')" confirm_copr
            if [[ "$confirm_copr" =~ ^[Yy]$ ]]; then
                sudo dnf copr enable -y dejan/lazygit && sudo dnf install -y lazygit
            fi
        fi

        if "$need_starship_sh"; then
            echo ""
            echo -e "\033[1;33mStarship prompt can be installed via its official installer.\033[0m"
            read -r -p "$(printf '\033[1;33mInstall Starship now? [y/N]: \033[0m')" confirm_ss
            if [[ "$confirm_ss" =~ ^[Yy]$ ]]; then
                curl -fsSL https://starship.rs/install.sh | sh
            fi
        fi
    else
        echo -e "\033[1;31mNeither pacman nor dnf was detected on this system.\033[0m"
        echo -e "Missing tools: ${missing[*]}"
    fi
}
install-tools "$@"
