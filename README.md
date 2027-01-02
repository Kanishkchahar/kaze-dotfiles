# ![Yoru Dotfiles for Arch Linux and Fedora](docs/images/yoru.svg)

**A Linux development workspace for Arch and Fedora.** Press **Alt+P** in Bash or Zsh, pick a Git project, and start editing. Neovim, Zsh and btop open in separate tabs in the project directory.

[Install](#install) · [Gallery](#project-workspaces) · [Icons](#yoru-line) · [Shortcuts](#shortcuts) · [Restore](#restore-or-uninstall) · [User guide](USER_GUIDE.md)

![Neovim in Kitty with the Aurora sample project](docs/images/nvim.png)

Yoru brings the same charcoal background and Rosé Pine colors to your prompt, Neovim, file previews, and Git diffs. Use Kitty tabs or tmux windows to switch between full-size terminals. On KDE Plasma, you can carry the look onto the desktop with Yoru Line icons.

## Install

On Arch or Fedora with KDE Plasma 6, run **`./install.sh --all`** from this checkout as your regular user. This installs the terminal and editor setup and selects Yoru Line as the desktop icon theme. It uses the components and dependencies listed in this repository. It leaves your Plasma layout, wallpaper and desktop effects alone.

Use a shallow clone to download just the latest version and preview the setup before installing.

```sh
git clone --depth 1 https://github.com/Kanishkchahar/yoru-dotfiles.git
cd yoru-dotfiles
./install.sh --all --dry-run
```

> [!IMPORTANT]
> The [installer](install.sh) copies files into your home directory, including `.bashrc`, `.bash_profile` and `.zshrc`. It backs up replaced files under `~/.config/kitty-setup-backups/` and skips existing symlinks. For a recognized older `update` link, it refreshes the local Yoru `update-system` script and keeps the link. Review the preview before continuing.

```sh
./install.sh --all
```

Use `./install.sh --icons-only` to refresh Yoru Line alone. Use `./install.sh` for the terminal setup and icon files while keeping your current desktop icon selection. Append `--dry-run` to preview changes.

The installer asks before using `sudo` for packages and before changing your login shell to Zsh. Open a new Kitty window and press **Alt+S** to explore commands, or run `dev .` from the checkout to try the workspace.

Both distributions get Kitty, Bash and Zsh configs, Starship, tmux, Neovim, Fastfetch, btop, bat and delta. A few tools differ by distribution.

| Tool | Arch Linux | Fedora |
| --- | --- | --- |
| Lazygit | Package | Optional COPR install |
| Yazi | Package and theme | Theme only |
| `nvtop`, `amdgpu_top` and the `update` command | Included | Skipped |

<details>
<summary>Existing installations and personal settings</summary>

Yoru was previously called Kaze and originally shipped as `kitty`. The original `kitty-setup` directories still hold shell helpers, backup files and install records. Keep those paths in place when updating.

The installer adds Git settings through a separate include. It keeps personal Lazygit configs and upgrades unmodified copies installed by Yoru. If it finds Codex, it adds a [scroll speed](USER_GUIDE.md#scrolling) only when none is set. It leaves Claude’s settings file alone and deploys the [OpenCode CLI config](opencode/cli.json) through the regular backup and replacement process.

Use `./install.sh --yes` only to accept all installer prompts automatically. For personal changes that should survive a reinstall, edit the source files in your clone as well.

</details>

## Project workspaces

**Alt+P** searches Git checkouts and worktrees, with recent projects first. The preview shows the branch, changes, latest commit, project type and files. Press **Ctrl+/** to toggle details, **Enter** to launch the [three-tab session](kitty/sessions/dev.session) or **Esc** to keep your current command line. A solid violet bar marks the current row. The rest of the list and the preview follow Kitty’s opacity setting.

The centered tab bar shows the current folder even with one tab. When you open more tabs, the numbers match the **Alt+1** through **Alt+9** shortcuts. In a project workspace, **Alt+1** selects Neovim, **Alt+2** selects the shell and **Alt+3** selects btop.

| Choose a project · `Alt+P` | Find a file · `Ctrl+Shift+F` |
| --- | --- |
| ![Project picker with recent projects, Aurora Git status and files](docs/images/projects.png) | ![File finder showing two palette matches and a syntax-highlighted Python preview](docs/images/finder.png) |
| Run `kitty-project` for the same picker, or `dev ~/Projects/aurora` to open any directory directly. | Open a file in Neovim or a directory in a new Kitty tab. |

By default, the [project picker](bin/kitty-project) searches three directory levels below home when you invoke it. To limit the search, add this line to `~/.bashrc` or `~/.zshrc`.

```sh
export KITTY_PROJECT_ROOTS="$HOME/Projects:$HOME/Setup"
```

## Everyday commands

Press **Alt+S** to search commands, descriptions, categories and your shell aliases. **Ctrl+F** stars or unstars the highlighted item. **Ctrl+/** toggles the preview. **Enter** inserts the command for editing or shows a shortcut reminder. **Esc** keeps your current input.

![Command search showing favorites, recent selections and sample Git status output](docs/images/commands.png)

![Starship showing a Git branch, working tree changes and Python version above a tree of project files](docs/images/shell.png)

Run `tree` for two levels of files with icons. Use `tree -a` for three levels including hidden files.

In tmux, press `Ctrl+A` then `c` for a new window in the same directory. Run `catp README.md` to preview a file. Use `Ctrl+A` then `n` or `p` to switch windows.

## Neovim

The [LazyVim setup](nvim/) shows hex colors inline. In Kitty, press `Ctrl+Shift+S` to search terminal scrollback in Neovim.

![Neovim showing inline color swatches for hex values in a Python file](docs/images/nvim.png)

## Git and files

| [Lazygit](lazygit/config.yml) · Review changes | [delta](.gitconfig) · Read a diff |
| --- | --- |
| ![Lazygit with changed files, branches and a preview of the selected change](docs/images/lazygit.png) | ![A delta diff with line numbers showing two new colors in the palette](docs/images/delta.png) |
| Run `lazygit` to inspect changes and stage files. If the diff stays blank, try `DELTA_PAGER=cat lazygit`. | Run `git diff` to see syntax highlighting and before-and-after line numbers in your pager. |

Run `yazi` to move between directories and preview files without opening an editor. The [Yazi theme](yazi/theme.toml) uses the terminal background and the same syntax colors as bat.

![Yazi showing adjacent projects, the Aurora directory and a Markdown preview](docs/images/files.png)

## Local settings

Keep personal aliases and machine-specific paths outside the checkout in `~/.config/yoru/local.zsh` or `~/.config/yoru/local.bash`. The matching shell reads this optional file before showing Fastfetch. The installer leaves both files untouched. Keep credentials in your usual credential manager.

## Fastfetch

Bash and Zsh show the same [summary](fastfetch/config.jsonc) as `fastfetch` and `ff` once per interactive terminal outside tmux. The box shrinks in narrow panes. This example uses sample data.

```text
╭─ demo@workstation ───────────────────╮
│                                      │
│  OS        Fedora Linux              │
│  Kernel    6.12.0                    │
│  Shell     zsh 5.9                   │
│  Uptime    2h 15m                    │
│  Memory    4.0 GiB / 16.0 GiB   25%  │
│  Storage 128.0 GiB / 512.0 GiB  25%  │
│                                      │
╰──────────────────────────────────────╯
```

The title uses your local username and hostname. To skip the startup display, add `export KITTY_SETUP_FASTFETCH=0` to [your local shell settings](#local-settings). Run `ff -c ~/.config/fastfetch/config-full.jsonc` for a detailed view or `btop` for live monitoring.

### Arch Linux tools

Run `update` to upgrade Arch and AUR packages, apps, developer tools and plugins with normal terminal prompts. Firmware installation requires confirmation. Preview the detected steps with `update --dry-run`. If a command fails, you can retry that step once. The final summary lists failures and elapsed time. Run `update --logs` for earlier results.

Run `update --menu` to see pending packages, failed systemd units and root disk usage. Press **r** to refresh. Use `update --list` to check Arch, AUR and Flatpak updates, or `update --full --dry-run --yes` to preview maintenance without applying it.

![Yoru maintenance menu, live update dashboard, package summary and searchable run history](docs/images/update.png)

Press **6** or run `update --logs` to open run history. Press **w** for warnings and errors, **/** to search or **r** to inspect raw output. The preview uses sample data. During an update, the dashboard tracks CPU, RAM, root disk usage and incoming network traffic. The top bar counts finished steps. Package download bars show speed and ETA when available. The summary highlights problems and lists peak readings alongside the step results.

Use `nvtop` to see GPU processes and `amdgpu_top --smi` for a compact AMD view. See the [Arch guide](USER_GUIDE.md#arch-updates) for controls and update options.

## Yoru Line

![Yoru Line preview with matching desktop folders, app icons and system tray symbols](docs/images/yoru-line.png)

[Desktop folders](icons/Yoru-Line/64x64/places/) use distinct colors from 32px up. Downloads is mint, Documents is blue and Pictures is rose. Other folders stay lavender. The [Places sidebar](icons/Yoru-Line/24x24/places/) and [system tray](icons/Yoru-Line/24x24/status/) use light outlines for dark panels.

The installer copies the [icon theme](icons/Yoru-Line/index.theme) to `~/.local/share/icons/Yoru-Line`. The `--all` option selects it automatically. You can also choose **Yoru Line** under **KDE System Settings → Colors & Themes → Icons**.

![Favorites, Network, locked folders, empty and full Trash, and pastel file icons at two sizes](docs/images/yoru-desktop.png)

When Yoru Line is active, the installer refreshes the desktop icons and Plasma’s folder view in the running session.

## Appearance

![Kaze palette with charcoal, rose, iris, foam, gold and love swatches and their hex values](docs/images/palette.svg)

[Kitty](kitty/kitty.conf) uses JetBrainsMono Nerd Font Mono at 13 pt, a **92% opaque** charcoal background and the desktop’s title bar. Each terminal has 20 pt of side padding. Blur is off to keep rounded corners clean on KDE. See [window controls](USER_GUIDE.md#window-controls) for opacity and movement. Edit the [terminal colors](kitty/theme.conf), [tab labels](kitty/tab_bar.py), [Starship prompt](starship.toml) or [shell colors](shell/colors.sh) independently.

Already use an AI coding tool? Yoru supplies [Codex syntax colors](bat/themes/rose-pine.tmTheme), a [Claude Code theme](claude/themes/kaze-nocturne.json) and [OpenCode system colors](opencode/cli.json). Install the clients separately and follow the [theme selection guide](USER_GUIDE.md#matching-other-terminal-tools).

<details>
<summary>About the screenshots</summary>

The terminal screenshots use the Aurora sample project and a solid background for readability. The installed defaults are 13 pt and 92% opacity. The project picker preview is rendered from terminal output with sample Git history. The Yoru Line preview is a mockup rendered from the [theme’s SVG files](icons/Yoru-Line/).

</details>

## Shortcuts

| Action | Keys |
| --- | --- |
| Search projects or commands | `Alt+P` or `Alt+S` |
| Find a file or directory | `Ctrl+Shift+F` |
| Open a tab or switch tabs | `Ctrl+Shift+T` or `Alt+1` through `Alt+9` |
| Reload Kitty or switch themes | `Ctrl+Shift+F5` or `Ctrl+Shift+F10` |

[Full keyboard guide](USER_GUIDE.md#kitty) · [Kitty bindings](kitty/keybindings.conf) · [tmux bindings](.tmux.conf)

## Health checks

From the clone, run `./doctor.sh` to compare the checkout with installed files and check the font and workspace tools. Local edits appear separately.

```sh
./doctor.sh --repo
python3 -m unittest discover -s tests -v
```

The [CI workflow](.github/workflows/checks.yml) runs checks on Arch and Fedora. The tests use temporary directories and stand-ins for network downloads and package transactions.

## Restore or uninstall

Run either command from your clone. Both leave packages and your login shell in place.

**Restore the latest backup** with `./uninstall.sh --restore-latest`. The script saves any files it replaces under `~/.config/kitty-setup-restore-snapshots/`.

**Remove managed files** with `./uninstall.sh`. It asks for confirmation and removes files matching install records. Local edits, symlinks and unrecorded files stay in place. After `--all`, removal also restores the previous icon choice if Yoru Line is still selected.
