#!/usr/bin/env bash
# Read-only checks for the checkout and, by default, this user's installation.
set -uo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")" || exit 1
case "${1:-}" in
    --repo) repo_only=true ;;
    '') repo_only=false ;;
    *) echo 'Usage: ./doctor.sh [--repo]' >&2; exit 2 ;;
esac
failures=0
fail() { printf 'FAIL  %s\n' "$*" >&2; ((++failures)); }
check() {
    local label=$1
    shift
    if "$@"; then printf 'OK    %s\n' "$label"; else fail "$label"; fi
}

for tool in bash zsh python3 kitty; do
    command -v "$tool" >/dev/null || fail "Missing command: $tool"
done
(( failures == 0 )) || exit 1
for file in .bashrc .bash_profile install.sh uninstall.sh doctor.sh dolphin/build.sh bin/* shell/*.{sh,bash}; do
    [[ -f $file ]] && bash -n "$file" || fail "Bash syntax: $file"
done
for file in .zshrc shell/colors.sh shell/common.sh; do
    zsh -n "$file" || fail "Zsh syntax: $file"
done

check 'Fastfetch, OpenCode, TOML and Python files' python3 -B - <<'PY'
import json, pathlib, plistlib, tomllib
root = pathlib.Path('.')
for file in [*root.glob('fastfetch/*.jsonc'), root / 'opencode/cli.json', root / 'claude/themes/kaze-nocturne.json']:
    json.loads(file.read_text())
for file in [root / 'starship.toml', root / 'yazi/theme.toml', *root.glob('helix/**/*.toml')]:
    config = tomllib.loads(file.read_text())
    if file.parent == root / 'helix/themes':
        # A [palette] header above the UI styles silently nests them in the palette.
        if any(key.startswith('ui.') for key in config.get('palette', {})):
            raise ValueError(f'{file}: move UI styles above [palette]')
plistlib.loads((root / 'bat/themes/rose-pine.tmTheme').read_bytes())
for file in [root / 'kitty/tab_bar.py', root / 'fastfetch/media.py', root / 'codex/scroll.py',
             root / 'lib/yoru/update_ui.py', root / 'lib/yoru/project_picker.py', root / 'lib/yoru/command_picker.py', root / 'lib/yoru/file_picker.py',
             *root.glob('dolphin/*.py'), *root.glob('shell/*.py')]:
    compile(file.read_bytes(), str(file), 'exec')
PY

check 'Kitty configuration and workspace session' kitty +runpy '
from pathlib import Path
from kitty.config import load_config
from kitty.session import parse_session
base = Path("kitty").resolve()
bad = []
opts = load_config(str(base / "kitty.conf"), accumulate_bad_lines=bad)
if bad:
    raise ValueError(bad)
project = "/tmp/project with spaces"
session, = parse_session((base / "sessions/dev.session").read_text(), opts, {"KITTY_PROJECT_DIR":project})
commands = []
for tab in session.tabs:
    if tab.layout != "stack" or len(tab.windows) != 1:
        raise ValueError("Expected a single terminal per tab")
    spec = tab.windows[0].launch_spec
    if spec.opts.cwd != project:
        raise ValueError("Workspace directory not preserved")
    commands.append(spec.args[0])
if commands != ["nvim", "zsh", "btop"] or session.active_tab_idx != 0:
    raise ValueError(commands)
'
if ! "$repo_only"; then
    for tool in fzf nvim btop fastfetch git starship eza bat zoxide tmux fc-match; do
        command -v "$tool" >/dev/null || fail "Missing command: $tool"
    done
    if command -v fc-match >/dev/null; then
        [[ $(fc-match -f '%{family}' 'JetBrainsMono Nerd Font Mono') == *'JetBrainsMono Nerd Font Mono'* ]] || fail 'JetBrainsMono Nerd Font Mono is missing'
    fi
    for file in .bashrc .zshrc shell/{common.sh,colors.sh,install-tools.bash} kitty/{kitty.conf,theme.conf,keybindings.conf,tab_bar.py,sessions/dev.session} bin/kitty-project bin/kitty-finder lib/yoru/{project,command,file}_picker.py; do
        case "$file" in
            kitty/*) dst="$HOME/.config/$file" ;;
            shell/*) dst="$HOME/.config/kitty-setup/$file" ;;
            bin/*|lib/*) dst="$HOME/.local/$file" ;;
            *) dst="$HOME/$file" ;;
        esac
        if [[ ! -f "$dst" ]]; then
            fail "Missing file: $dst"
        elif ! cmp -s "$file" "$dst"; then
            echo "NOTE  Local edits in $dst"
        fi
    done
    [[ -x "$HOME/.local/bin/kitty-project" ]] || fail 'Workspace launcher is not executable'
    command -v kitty-project >/dev/null || fail 'Add ~/.local/bin to PATH for kitty-project'
    for file in .bashrc .config/kitty-setup/shell/{common.sh,colors.sh,install-tools.bash}; do
        bash -n "$HOME/$file" || fail "Installed Bash syntax: $file"
    done
    for file in .zshrc .config/kitty-setup/shell/{common.sh,colors.sh}; do
        zsh -n "$HOME/$file" || fail "Installed Zsh syntax: $file"
    done
    if command -v pacman >/dev/null && [[ ! -x /usr/bin/amdgpu_top && ! -x "$HOME/.local/lib/kitty-setup/amdgpu_top" ]]; then
        echo 'NOTE  Optional AMD monitor is missing. The Arch installer offers amdgpu_top.'
    fi
    check 'Installed Kitty configuration' kitty +runpy '
from kitty.config import load_config
from os.path import expanduser
bad = []
load_config(expanduser("~/.config/kitty/kitty.conf"), accumulate_bad_lines=bad)
if bad:
    raise ValueError(bad)
'
    if [[ -f "$HOME/.config/btop/btop.conf" ]]; then
        grep -Eq '^theme_background *= *false' "$HOME/.config/btop/btop.conf" || echo 'NOTE  btop paints its own background'
    fi
fi
if (( failures )); then
    printf '%d check(s) failed.\n' "$failures" >&2
    exit 1
fi
echo 'All checks passed.'
