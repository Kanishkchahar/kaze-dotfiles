# ![Yoru Dotfiles for Arch Linux and Fedora](docs/images/yoru.svg)

**A Linux development workspace for Arch and Fedora.** Press **Alt+P** in Bash or Zsh, pick a Git project, and start editing. Neovim and a shell open side by side in the project directory, with btop running in a second tab.

[Install](#install) · [Gallery](#project-workspaces) · [Icons](#yoru-line) · [Dolphin](#yoru-dolphin) · [Shortcuts](#shortcuts) · [Restore](#restore-or-uninstall) · [User guide](USER_GUIDE.md)

![A rounded rose frame surrounds two numbered Kitty tabs. The active Aurora tab shows Neovim beside a Zsh pane with color swatches and passing tests. The second tab is Monitor.](docs/images/workspace.png)

Yoru brings the same charcoal background and Rosé Pine colors to your prompt, editors, file previews, and Git diffs. Kitty and tmux both use H/J/K/L for pane navigation. On KDE Plasma, you can carry the look onto the desktop with Yoru Line icons.

## Install

On Arch or Fedora with KDE Plasma 6, run **`./install.sh --all`** from this checkout as your regular user. This installs the terminal and editor setup, selects Yoru Line as the desktop icon theme, and builds and applies Yoru Dolphin. It uses the components and dependencies listed in this repository. It leaves your Plasma layout, wallpaper and desktop effects alone.

To get a fresh copy and preview the full setup, run

```sh
git clone https://github.com/Kanishkchahar/yoru-dotfiles.git
cd yoru-dotfiles
./install.sh --all --dry-run
```

> [!IMPORTANT]
> The [installer](install.sh) copies files into your home directory, including `.bashrc`, `.bash_profile` and `.zshrc`. It backs up replaced files under `~/.config/kitty-setup-backups/` and skips existing symlinks. Review the preview before continuing.

```sh
./install.sh --all
```

Reopen Dolphin after installation. Sign out and back in if the installer adds a Qt plugin path.

Use `./install.sh --icons-only` to update just Yoru Line. Use `./install.sh` for the terminal setup and icon files or `./install.sh --dolphin` to include Dolphin while keeping the current desktop icon selection. Append `--dry-run` to any of these commands to preview changes.

The installer asks before using `sudo` for packages and before changing your login shell to Zsh. Open a new Kitty window and press **Alt+S** to explore commands, or run `dev .` from the checkout to try the workspace.

Both distributions get Kitty, Bash and Zsh configs, Starship, tmux, Neovim, Helix, Fastfetch, btop, bat and delta. A few tools differ by distribution.

| Tool | Arch Linux | Fedora |
| --- | --- | --- |
| Lazygit | Package | Optional COPR install |
| Yazi | Package and theme | Theme only |
| `nvtop`, `amdgpu_top` and the `update` menu | Included | Skipped |

<details>
<summary>Existing installations and personal settings</summary>

Yoru was previously called Kaze and originally shipped as `kitty`. The original `kitty-setup` directories still hold shell helpers, backup files and install records. Keep those paths in place when updating.

The installer adds Git settings through a separate include. It keeps personal Lazygit configs and upgrades unmodified copies installed by Yoru. If it finds Codex, it adds a [scroll speed](USER_GUIDE.md#scrolling) only when none is set. It leaves Claude’s settings file alone and deploys the [OpenCode CLI config](opencode/cli.json) through the regular backup and replacement process.

Use `./install.sh --yes` only to accept all installer prompts automatically. For personal changes that should survive a reinstall, edit the source files in your clone as well.

</details>

## Project workspaces

**Alt+P** searches Git checkouts and worktrees. Preview the files, press Enter to launch the [two-tab session](kitty/sessions/dev.session), or press Esc to keep your current command line.

The centered tab bar shows the current folder even with one tab. When you open more tabs, the numbers match the **Alt+1** through **Alt+9** shortcuts. In the workspace above, **Alt+2** switches to btop and **Alt+1** brings you back to the editor and shell.

| Choose a project · `Alt+P` | Find a file · `Ctrl+Shift+F` |
| --- | --- |
| ![Project picker with the Aurora repository selected and its files listed](docs/images/projects.png) | ![File finder showing two palette matches and a syntax-highlighted Python preview](docs/images/finder.png) |
| Run `kitty-project` for the same picker, or `dev ~/Projects/aurora` to open any directory directly. | Open a file in Neovim or a directory in a new Kitty tab. |

By default, the [project picker](bin/kitty-project) searches three directory levels below home when you invoke it. To limit the search, add this line to `~/.bashrc` or `~/.zshrc`.

```sh
export KITTY_PROJECT_ROOTS="$HOME/Projects:$HOME/Setup"
```

## Everyday commands

Forgot an alias? Press **Alt+S** and type a task such as `tree`. Enter puts the selected command at your prompt so you can edit it before running it. Selecting a keyboard shortcut shows a reminder.

![Command search with tree and tree -a results beside usage help](docs/images/commands.png)

| Bash and Zsh · Starship | tmux · bat |
| --- | --- |
| ![Starship shows a Git branch, working tree changes and Python version above a tree of project files](docs/images/shell.png) | ![A tmux session with a directory tree and syntax-highlighted Python tests in adjacent panes](docs/images/tmux.png) |
| Run `tree` for two levels of files with icons. Use `tree -a` for three levels including hidden files. | Start `tmux`, press `Ctrl+A` then `Enter` to split, and run `catp README.md` to preview a file. |

## Editors

| [Neovim](nvim/) · LazyVim | [Helix](helix/) · Rosé Pine Glass |
| --- | --- |
| ![Neovim showing inline color swatches for hex values in a Python file](docs/images/nvim.png) | ![Helix showing the same Python file with relative line numbers and two buffer tabs](docs/images/helix.png) |
| Inspect hex colors inline, jump between files and search terminal scrollback with `Ctrl+Shift+S` in Kitty. | Press `Space` then `f` to find a file, `Space /` to search across the project, or `Ctrl+S` to save. |

## Git and files

| [Lazygit](lazygit/config.yml) · Review changes | [delta](.gitconfig) · Read a diff |
| --- | --- |
| ![Lazygit with changed files, branches and a preview of the selected change](docs/images/lazygit.png) | ![A delta diff with line numbers showing two new colors in the palette](docs/images/delta.png) |
| Run `lazygit` to inspect changes and stage files. If the diff stays blank, try `DELTA_PAGER=cat lazygit`. | Run `git diff` to see syntax highlighting and before-and-after line numbers in your pager. |

Run `yazi` to move between directories and preview files without opening an editor. The [Yazi theme](yazi/theme.toml) uses the terminal background and the same syntax colors as bat.

![Yazi showing adjacent projects, the Aurora directory and a Markdown preview](docs/images/files.png)

## Fastfetch

| Startup dashboard · `ff` | Live monitoring · `btop` |
| --- | --- |
| ![Fastfetch in Kitty with a gradient Arch logo and System, Hardware and Workspace panels](docs/images/fastfetch.png) | ![btop showing CPU and GPU activity, memory usage and disk space in the Rosé Pine Glass theme](docs/images/monitor.png) |
| Bash and Zsh show the dashboard once per interactive shell outside tmux. Run `ff` again after resizing. | Watch CPU, GPU, memory and disk usage from the Monitor tab while a build runs. |

Fastfetch switches from the full dashboard at **110 columns** to a compact layout at **60–109**. Below **60**, it shows OS, uptime and memory. To skip the startup display, add `export KITTY_SETUP_FASTFETCH=0` near the top of your shell config.

### Arch Linux tools

Run `update` to open the maintenance menu. Use `update --list` to check Arch, AUR and Flatpak updates, or `update --full --dry-run --yes` to preview maintenance without applying it.

![Arch update menu with full and selective updates, package checks, cleanup, mirrors and logs](docs/images/update.png)

Use `nvtop` to see GPU processes and `amdgpu_top --smi` for a compact AMD view. See the [Arch guide](USER_GUIDE.md#arch-updates) for controls and update options.

## Yoru Line

![Yoru Line preview with a white dolphin on the lavender launcher, matching desktop folders, app icons and system tray symbols](docs/images/yoru-line.png)

The [Dolphin launcher](icons/Yoru-Line/64x64/apps/org.kde.dolphin.svg) adds a white dolphin to the lavender folder so you can spot it in the dock. [Desktop folders](icons/Yoru-Line/64x64/places/) use the same artwork as Yoru Dolphin from 32px up. Downloads is mint, Documents is blue and Pictures is rose. Other folders stay lavender. The [Places sidebar](icons/Yoru-Line/24x24/places/) and [system tray](icons/Yoru-Line/24x24/status/) use light outlines for dark panels.

The installer copies the [icon theme](icons/Yoru-Line/index.theme) to `~/.local/share/icons/Yoru-Line`. The `--all` option selects it automatically. You can also choose **Yoru Line** under **KDE System Settings → Colors & Themes → Icons**.

![Favorites, Network, locked folders, empty and full Trash, and pastel file icons at two sizes](docs/images/yoru-desktop.png)

Yoru Line and Dolphin share the same pastel file icons. Image and video thumbnails still take priority. When Yoru Line is active, the installer refreshes the desktop icons and Plasma’s folder view in the running session.

## Yoru Dolphin

![Midnight Lavender in Dolphin with pastel special folders and two columns of file details](docs/images/yoru-dolphin.png)

Run `./dolphin/install.py` for the [Dolphin theme](dolphin/README.md) alone, or `./install.sh --all` for the full setup including the desktop icons. Both panels are opaque and resizable. The theme keeps your folder zoom, bookmarks and window layout. See the [build dependencies and restore instructions](dolphin/README.md#install) before installing.

For Spacebar media controls, batch image exports, Markdown links, GitHub shortcuts, project badges and folder size charts, see [optional Dolphin tools](dolphin/README.md#optional-tools). Enable them together with `./dolphin/install.py --features all` or choose individual features.

## Appearance

![Kaze palette with charcoal, rose, iris, foam, gold and love swatches and their hex values](docs/images/palette.svg)

[Kitty](kitty/kitty.conf) uses JetBrainsMono Nerd Font Mono at 13 pt, a **92% opaque** charcoal background and the desktop’s title bar. Panes have 20 pt of side padding and a thin divider between splits. Blur is off to keep rounded corners clean on KDE. See [window controls](USER_GUIDE.md#window-controls) for opacity and movement. Edit the [terminal colors](kitty/theme.conf), [tab labels](kitty/tab_bar.py), [Starship prompt](starship.toml) or [shell colors](shell/colors.sh) independently.

Already use an AI coding tool? Yoru supplies [Codex syntax colors](bat/themes/rose-pine.tmTheme), a [Claude Code theme](claude/themes/kaze-nocturne.json) and [OpenCode system colors](opencode/cli.json). Install the clients separately and follow the [theme selection guide](USER_GUIDE.md#matching-other-terminal-tools).

<details>
<summary>About the screenshots</summary>

The terminal screenshots use Kitty with the Aurora sample project, 15 pt type and a solid background for readability. The installed defaults are 13 pt and 92% opacity. The pickers use expanded layouts, and the project list shows folder names only. The Fastfetch preview hides the network address. The Yoru Line preview is a mockup rendered from the [theme’s SVG files](icons/Yoru-Line/).

</details>

## Shortcuts

| Action | Keys |
| --- | --- |
| Search projects or commands | `Alt+P` or `Alt+S` |
| Find a file or directory | `Ctrl+Shift+F` |
| Split the current pane | `Ctrl+Shift+Enter` or `Ctrl+Shift+-` |
| Move between panes | `Ctrl+Shift+H/J/K/L` |
| Zoom a pane or restore the layout | `Ctrl+Shift+Z` |
| Open a tab or switch tabs | `Ctrl+Shift+T` or `Alt+1` through `Alt+9` |
| Reload Kitty or switch themes | `Ctrl+Shift+F5` or `Ctrl+Shift+F10` |

[Full keyboard guide](USER_GUIDE.md#kitty) · [Kitty bindings](kitty/keybindings.conf) · [tmux bindings](.tmux.conf) · [Helix bindings](helix/config.toml)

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

**Remove managed files** with `./uninstall.sh`. It asks for confirmation and removes files matching install records. Local edits, symlinks and unrecorded files stay in place. After `--all`, removal also restores the previous icon choice if Yoru Line is still selected and removes Dolphin styling that the full installer first installed. Use `./uninstall.sh --dolphin` to also restore an independently installed Yoru Dolphin theme.
