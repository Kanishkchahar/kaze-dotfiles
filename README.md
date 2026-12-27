# Kitty Setup

A Kitty terminal setup for **Arch Linux and Fedora** with a charcoal background, Rosé Pine accents, and a Starship prompt. Bash and Zsh share the same command search, file shortcuts, and Fastfetch dashboard. The repository also includes configurations for Neovim, Helix, tmux, bat, and btop.

[Install](#install) · [Appearance](#appearance) · [Shortcuts](#shortcuts) · [Restore or uninstall](#restore-or-uninstall) · [Full user guide](USER_GUIDE.md)

![Kitty with a charcoal background, a Rosé Pine Arch logo, and Fastfetch panels for system, hardware, and workspace details](terminal_screenshot_20261227.png)

*Fastfetch on Arch Linux and KDE Plasma with Kitty at 92% opacity. The network address is hidden in this preview.*

## Install

Run these commands as your normal user with Git installed.

```sh
git clone https://github.com/Kanishkchahar/kitty.git
cd kitty
./install.sh
```

**Before you install**, review [install.sh](install.sh). It copies configuration files into your home directory, including `.bashrc` and `.zshrc`. It backs up files it replaces under `~/.config/kitty-setup-backups/` and skips existing symlinks.

The installer detects `pacman` or `dnf`, asks before installing packages with `sudo`, and offers to make Zsh your login shell. Use `./install.sh --yes` only if you want to accept those prompts automatically.

Open a new Kitty window after installation. Press **Alt+S** to search for commands, or run `ff` to display the dashboard.

## Appearance

Kitty uses **JetBrainsMono Nerd Font Mono** at 13 pt, bright text (`#f5f5f5`), and a neutral background (`#121212`). The background is **92% opaque** so only a little of the desktop shows through. On KDE Wayland, Kitty requests native blur and KWin controls its strength.

To adjust the current window, press **Ctrl+Shift+A**, release the keys, then press one of the following.

| Key | Effect |
| --- | --- |
| `M` | Increase opacity by 5 percentage points |
| `L` | Decrease opacity by 5 percentage points |
| `D` | Restore the configured default of 92% |
| `1` | Make the background solid |

For a permanent change, edit `background_opacity` in `~/.config/kitty/kitty.conf` and press `Ctrl+Shift+F5`. Set `background_blur 0` to turn off blur in Kitty. If the background is translucent but sharp, check that your desktop supports blur and that the effect is enabled.

The installer copies files from the repository. To keep your changes across reinstalls, update the corresponding source files too.

| Source | What it controls |
| --- | --- |
| [kitty.conf](kitty/kitty.conf) | Font, window size, opacity, and blur |
| [theme.conf](kitty/theme.conf) | Text, background, cursor, and ANSI colors |
| [keybindings.conf](kitty/keybindings.conf) | Keyboard shortcuts |
| [tab_bar.py](kitty/tab_bar.py) | Rounded tabs, labels, and status badges |
| [starship.toml](starship.toml) | Shell prompt, Git status, and language versions |
| [common.sh](shell/common.sh) | Shared Bash and Zsh commands and Fastfetch layout selection |

## Shortcuts

| Shortcut | Action |
| --- | --- |
| `Alt+S` | Search commands and aliases in Bash or Zsh |
| `Ctrl+Shift+F` | Find a file or directory with a preview |
| `Ctrl+Shift+Enter` / `Ctrl+Shift+-` | Split horizontally / vertically in the current directory |
| `Ctrl+Shift+H/J/K/L` | Move left, down, up, or right between panes |
| `Ctrl+Shift+Z` | Zoom the current pane or restore the previous layout |
| `Ctrl+Shift+T` | Open a tab in the current directory |
| `Ctrl+Shift+Alt+T` | Rename the current tab |
| `Alt+1` through `Alt+9` | Switch tabs by number |
| `Ctrl+Shift+S` | Search scrollback in Neovim with `/` and quit with `q` |
| `Ctrl+Shift+F10` | Open the theme switcher |
| `Ctrl+Shift+F5` | Reload the Kitty configuration |

In command search, press Enter to place a command at the prompt. You can edit it before pressing Enter again to run it. Selecting a keyboard shortcut displays a reminder and leaves your input intact.

## Fastfetch

Interactive Bash and Zsh sessions show the dashboard once at startup outside tmux. Run `ff` after resizing the window to choose a layout for the new width.

| Terminal width | Layout | Command to force the layout |
| --- | --- | --- |
| 110 columns or more | Full dashboard with the gradient Arch logo | `ff --config ~/.config/fastfetch/config.jsonc` |
| 60–109 columns | Compact dashboard | `ff --config ~/.config/fastfetch/config-compact.jsonc` |
| Below 60 columns | OS, uptime, and memory | `ff --config ~/.config/fastfetch/config-minimal.jsonc` |

To skip the startup dashboard, set `export KITTY_SETUP_FASTFETCH=0` near the top of `~/.bashrc` or `~/.zshrc`. You can still run `ff` manually or pass it any Fastfetch options.

## Everyday commands

| Command | What it does |
| --- | --- |
| `tree` | Show two directory levels with icons using eza |
| `tree -a Downloads` | Show three levels in Downloads, including hidden files |
| `catp README.md` | View a file with syntax highlighting in bat |
| `zed .` | Open the current folder in Zed if installed, including as `zeditor` |
| `dev` | Open the [development session](kitty/sessions/dev.session) in a new Kitty window |
| `btop` | Monitor system activity |

### Arch Linux tools

The Arch installer also includes `yazi` for browsing files, `nvtop` for monitoring GPU processes, and `amdgpu_top` for AMD GPU activity, memory, and sensors.

**AMD monitoring.** Run `amdgpu_top` for the full interface or `amdgpu_top --smi` for a compact view. The [launcher](bin/amdgpu_top) in `~/.local/bin` defaults to dark mode and respects explicit `--light` or `--dark` options. Version 0.11.5 uses its own gray and teal palette. Press `T` in the full interface to switch modes. On Fedora, the launcher requires a separately installed `/usr/bin/amdgpu_top`.

**System updates.** Run `update` for the maintenance menu or `update --full --dry-run --yes` to preview a full run. See `update --help` for selective updates, cleanup, package lists, and mirror management. Set `ANIMATIONS=false` in `~/.config/update-system.conf` to disable animations, or run `NO_COLOR=1 update` to disable colors.

## KDE icons

The installer adds **Kaze-dark** and **Kaze-WhiteSur** and leaves your active icon theme unchanged. To use WhiteSur folders and file icons with Kaze-dark application icons, select **Kaze-WhiteSur** in **System Settings → Colors & Themes → Icons**. This affects Dolphin and other applications that use the desktop icon theme.

[Icon sources and licenses](icons/Kaze-WhiteSur/README.md)

## Restore or uninstall

Run either command from the cloned repository.

| Goal | Command | Result |
| --- | --- | --- |
| Restore the latest backup | `./uninstall.sh --restore-latest` | Copies back the files in the newest backup and saves any files it replaces under `~/.config/kitty-setup-restore-snapshots/`. |
| Remove managed files | `./uninstall.sh` | Asks for confirmation and removes files that still match the installer’s records. Modified files, symlinks, and files without records are preserved. |

Neither command removes installed packages or changes your login shell.
