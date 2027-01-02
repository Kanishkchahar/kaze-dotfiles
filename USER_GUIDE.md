# Yoru Dotfiles · Quick reference

[Preview the workspace and install Yoru](README.md#install) on Arch Linux or Fedora. Run `./install.sh --dry-run` from the checkout to see what would change. The installer offers to change your login shell to Zsh. Use `--yes` only if you want to accept all prompts. Backups live in `~/.config/kitty-setup-backups/`.

## Kitty

Kitty uses a neutral charcoal background (`#121212`) at 92% opacity, bright text (`#f5f5f5`), and Rosé Pine accents. Each tab shows one terminal at a time with 20 pt of padding on the left and right.

Press `Ctrl+Shift+A`, release it, then press `M` or `L` to adjust opacity, `D` to restore 92%, or `1` for a solid background.

Kitty remembers the last window size and whether it was maximized. With no saved size, it starts at 150 columns × 37 rows. The Arch and Fedora installers provide **JetBrainsMono Nerd Font Mono**, configured at 13 pt with normal line spacing and a slashed zero. Starship uses a warm rose/gold prompt.

The centered tab bar stays visible even with one tab. Shell tabs show the current folder, and tools like Codex show the app and folder together (`codex · aurora`). Open a second tab to see tab numbers. The active tab stays pink. Inactive tabs cycle through six colors by position, alternating lighter and darker shades to make the arrows easier to see. Press `Ctrl+Shift+Alt+T` to set a custom name or clear it to restore automatic naming.

| Shortcut | Action |
| --- | --- |
| `Alt+P` | Search projects at the Bash or Zsh prompt |
| `Alt+S` | Search commands and shortcuts |
| `Ctrl+R` | Search commands you previously ran in Bash or Zsh |
| `Ctrl+Shift+T` | New tab |
| `Ctrl+Shift+Alt+T` | Rename the current tab |
| `Ctrl+Shift+W` | Close tab |
| `Alt+1..9` | Switch to tab |
| `Ctrl+=` | Increase font size |
| `Ctrl+-` | Decrease font size |
| `Ctrl+Shift+F5` | Reload Kitty config |
| `Ctrl+Shift+S` / `Ctrl+Shift+F8` | Open terminal scrollback in Neovim (press `q` to exit) |
| `Ctrl+Shift+F10` | Open the theme switcher |
| `Ctrl+Shift+F` | Open a file in Neovim or a folder in a new Kitty tab |
| `Ctrl+T` | Insert selected paths at the Bash or Zsh prompt |
| `Ctrl+Shift+Alt+G` | Show last command output in a pager |
| `Ctrl+Shift+U` | Pick a URL from terminal output |
| `Ctrl+Shift+E` | Pick a path and open it in Neovim |
| `Ctrl+Shift+A > M/L` | Increase / decrease background opacity |

### Project picker

Press **Alt+P** in Bash or Zsh and type part of a project name or parent folder. The mint arrow and violet bar mark the current project. Clock icons mark recent projects. The preview and other rows follow Kitty’s opacity.

Use **↑** and **↓** to preview a project’s Git status, latest commit and files. On narrow screens the preview moves below the list. **Ctrl+/** hides or shows the preview. **Enter** opens the workspace and **Esc** cancels.

The launcher stores up to ten recent Git project paths locally in `~/.local/state/yoru/projects` under the default state directory. Only projects inside the current search roots appear. Set `export YORU_PROJECT_HISTORY=0` to disable history.

### Command search

Press **Alt+S** in Bash or Zsh. Type a command, category or part of a description and use **↑** or **↓** to browse. The preview shows usage help and examples for common commands. Sample output is illustrative. Browsing never runs the highlighted command.

| Key | Action |
| --- | --- |
| `Ctrl+F` | Star or unstar the selected item |
| `Ctrl+/` | Toggle the preview |
| `Enter` | Insert the command for editing or display a shortcut reminder |
| `Esc` | Return to the original command line |

The initial favorites are `gs`, `tree` and `rg`. Favorites appear first, followed by up to ten recent selections. The picker stores names locally in `~/.local/state/yoru/commands/` by default. Set `export YORU_COMMAND_HISTORY=0` to turn off recent selections while keeping favorites.

### File finder

Press **Ctrl+Shift+F** to open a file or folder, or **Ctrl+T** to insert its path. Type to filter, use **↑** and **↓** to browse and press **Enter** to select. **Ctrl+/** toggles the preview. Press **Esc** to cancel.

The preview moves below the list in narrow windows. It shows two levels of a folder or up to 300 lines of text from the first MiB of a file. Binary files show a size summary. Paths with control characters or trailing whitespace are omitted to avoid inserting an incorrect path.

### Shell history

Press **Ctrl+R** at the prompt and type part of a previous command. Gold highlights show matches and the violet bar marks the current command. Use **↑** and **↓** to browse. Press **Ctrl+R** again to switch between ranked matches and history order.

**Enter** puts the command on the prompt for editing. Press **Enter** again to run it. **Esc** returns to your original line.

### tmux windows

Press `Ctrl+A` then `c` to create a window in the current directory. Switch windows with `Ctrl+A` then `n` or `p`. Split shortcuts are disabled. Split requests from the tmux menu or scripts open a separate window.

### Scrolling

Kitty scrolls six lines per wheel tick and doubles touchpad movement. Reload Kitty with `Ctrl+Shift+F5` after editing `wheel_scroll_multiplier` or `touch_scroll_multiplier` in `~/.config/kitty/kitty.conf`.

Apps that handle mouse input have their own settings. Restart an open app to pick up changes.

| App | Default |
| --- | --- |
| tmux | Six lines in both copy modes. Apps inside a pane still receive their own mouse events. |
| Neovim, Helix and Lazygit | Six lines vertically via `mousescroll`, `scroll-lines` and `scrollHeight`, respectively. |
| Codex | `mouse_scroll_speed = 3.0` under `[tui]` in `~/.codex/config.toml`. The installer checks for the CLI or an existing config and keeps any explicit speed. If you install Codex later, add the setting or rerun the installer. |
| Claude Code | Bash and Zsh default `CLAUDE_CODE_SCROLL_SPEED` to `3` unless already set. Open a new shell to load it. |
| OpenCode | `scroll.speed` is `3` with acceleration disabled in `~/.config/opencode/cli.json`. |

### Window controls

On KDE, drag the title bar above the tabs to move Kitty. Right-click the title bar to open the window menu, or drag an edge or corner to resize. Right-clicking in the terminal still pastes from the clipboard when the running app isn't handling mouse input.

You can also hold `Meta` (the Windows key) and drag anywhere in the window with the left mouse button to move it or the right button to resize it.

For a permanent opacity change, edit `background_opacity` and press `Ctrl+Shift+F5`. Blur is off by default because KWin can draw a rectangular blur behind rounded corners. Open a new Kitty instance after changing `background_blur`.

## Fastfetch layouts

Opening an interactive Bash or Zsh terminal outside tmux shows the same [Rosé Pine summary](fastfetch/config.jsonc) as `fastfetch` or `ff`. Set `export KITTY_SETUP_FASTFETCH=0` near the top of your shell config to skip the greeting.

Memory and root filesystem usage turn amber at 70% and red at 90%. Below 70% the percentages are green. The box fits 40 columns and [shrinks in narrower panes](fastfetch/narrow.py). Below 28 columns, the usage rows show only percentages. Run `ff` after resizing to redraw the box. Explicit Fastfetch options bypass the automatic layout.

| Layout | Command |
| --- | --- |
| Default | `fastfetch` or `ff` |
| Full dashboard | `ff -c ~/.config/fastfetch/config-full.jsonc` |
| Compact dashboard | `ff -c ~/.config/fastfetch/config-compact.jsonc` |
| Text only | `ff -c ~/.config/fastfetch/config-minimal.jsonc` |

## Terminal motion

The rose cursor trail fades within 320 ms. The cursor fades in and out while idle and stops blinking after 12 seconds. The silent bell fades over 180 ms. For an optional focus highlight and smoother cursor trail, install `shader-slang` on Arch, uncomment `custom_shaders kaze-motion` in `~/.config/kitty/kitty.conf` and press `Ctrl+Shift+F5`.

## Arch updates

| Command | Action |
| --- | --- |
| `update` | Upgrade packages, apps, tools and plugins in the terminal |
| `update --dry-run` | Preview the detected commands without running them |
| `update --yes` | Auto-confirm Arch, AUR and Flatpak updates. Skip retry prompts and firmware installation |
| `update --logs` | Review step results, durations and errors from past runs |
| `update --menu` | Open the menu. Use arrows or `j` and `k`, press Enter to select, or `q` to quit |
| `check-updates` | Show pending packages and available versions in a read-only terminal report |
| `check-updates --counts` | Print three values in Arch, AUR and Flatpak order for scripts |
| `update --list` | Check Arch, AUR and Flatpak together without installing packages |
| `update --full --dry-run --yes` | Preview maintenance steps without applying updates |
| `update --no-animation` | Turn off updater motion for this run |

Plain `update` uses `yay` or `paru` when present and falls back to `sudo pacman -Syu`. Set `AUR_HELPER=paru` in `~/.config/update-system.conf` to prefer paru. Only one update or maintenance run can modify packages at a time. Previews can run alongside updates and leave history unchanged.

In an interactive terminal, a failed step offers one retry, except during firmware installation. A failed system upgrade stops the run. Later failures are collected and reported at the end with a nonzero exit status. The summary shows successful and failed step counts and elapsed time. Plain runs log step names, timings and outcomes without capturing terminal output. Set `LOG_RETENTION=10` in the same file to keep the ten most recent logs.

The command checks for Flatpak, Snap, uv, pipx, global npm and pnpm packages, rustup, cargo-update, GitHub CLI extensions, Lazy and Mason in Neovim, and the six Zsh plugins installed by Yoru. It uses fast-forward pulls for those plugins. On AC power, fwupd checks for firmware and asks before installation. Project dependencies, cleanup and reboots are outside this command. Use `update --full` for the separate maintenance workflow.

Run `check-updates` for a quick report. Flatpak lists application IDs with **Update ready**. An **unknown** count means the check failed and the total covers only successful checks. An **unavailable** source has no installed helper. Narrow windows show packages grouped by source. Redirecting the output or setting `NO_COLOR=1` gives plain text.

The interactive menu checks Arch, AUR and Flatpak in the background. Press **r** to refresh the counts and failed systemd units. **…** means checking, **?** means unknown and **–** means the source is unavailable. You can choose an action while checks run. Dry runs skip the background queries.

During a run, the timeline follows the selected steps and leaves the lower part of the terminal free for package output and prompts. The live messages and saved events share the same timestamps and status labels. The progress bar counts finished steps, including skips and failures. Recognized pacman downloads show a moving bar, speed and ETA. At 100% the clock shows elapsed time. Other formats keep their native details. Live previews show a meter when a command reports a percentage. Installs and upgrades appear in mint and removals in amber.

The summary compares local Arch and AUR versions and active Flatpak commits before and after the package steps. It shows up to three changes. Open `update --logs` for all recorded changes under **PKG**. Cleanup reports the net gain in free space on `/` during that step. Other disk activity can affect this estimate. The reboot hint uses the running kernel’s module directory and firmware update status.

**CPU**, **RAM** and **DISK /** track system-wide CPU utilization, memory usage based on available RAM and root filesystem capacity in use. The completion screen highlights failed steps and warnings, with peak CPU, RAM and incoming network rates sampled during the run. A dash means a reading was unavailable or the run finished too quickly to collect it.

**System RX** charts incoming traffic across all non-loopback interfaces using Linux network counters. Other apps and VPNs can affect this value. Package-specific download details come from the package manager below the dashboard.

The [terminal renderer](lib/yoru/update_ui.py) uses Python 3 and needs at least 64 columns and 20 rows. Resizing during a run returns to regular output to keep prompts visible. Set `ANIMATIONS=false` in `~/.config/update-system.conf` to refresh only on step changes.

Use `NO_COLOR=1 update --menu` for plain output and `update --help` for available actions. The [updater](bin/update) checks sources in parallel and applies package changes in sequence.

### Run history

Press **6** in the menu or run `update --logs` to browse local logs, newest first. The viewer opens in Events. Raw shows the saved command output with terminal escape sequences removed. Interactive package prompts stay in the foreground and are not recorded. Redirecting `update --logs` prints the latest saved file.

| Keys | Action |
| --- | --- |
| `[` / `]` | Older / newer run |
| `↑` / `↓` or `k` / `j` | Scroll one line |
| `PgUp` / `PgDn` or `g` / `G` | Scroll one page or jump to the first / last line |
| `w` | Toggle warnings and errors |
| `r` | Toggle raw output |
| `/` then `Enter` | Filter the current view by text |
| `c` | Clear the filter |
| `q` | Leave history |

### AMD monitoring

Run `amdgpu_top` for the full interface or `amdgpu_top --smi` for a compact view. The [launcher](bin/amdgpu_top) defaults to dark mode and respects `--light` and `--dark`. Press `T` in the full interface to switch modes. The launcher prefers `/usr/bin/amdgpu_top` and also accepts `~/.local/lib/kitty-setup/amdgpu_top`. Update a user-local binary separately.

## KDE icons

Run `./install.sh --all` to install the terminal setup and select Yoru Line in Plasma. Preview with `./install.sh --all --dry-run`.

The installer deploys **Yoru Line** to `~/.local/share/icons/Yoru-Line`. It includes matching headphone artwork for Bluetooth headset devices such as Cosmobuds.

For an icon update alone, run `./install.sh --icons-only`. It keeps the current theme selection and skips the terminal and package setup. On Plasma, the installer uses `busctl` to refresh the icons and desktop items when Yoru Line is selected. If you installed outside the desktop session, focus the desktop and press **F5** to refresh it.

## Theme & Transparency

Kitty uses a charcoal background at 92% opacity. Its ANSI palette uses mint for success, gold for warnings, red for errors, sky blue for information, lavender for branches and aqua for links.

* **cmatrix** uses mint rain and white highlights. Try `cmatrix -C blue` for sky blue or `cmatrix -r` for multiple colors. Keep `color0` equal to `background` in `kitty/theme.conf` so tools that paint black cells blend into the window.
* **Bash and Zsh** share file colors and fzf highlights in `shell/colors.sh`. Directories are blue, executables are mint and symlinks are aqua. The current picker row has a solid violet background with bold white text and gold matches. Checked items have a mint check mark and, on supported fzf versions, a teal background. Previews stay transparent.
* **update --menu** and its log viewer use the terminal background between highlighted rows and panels.

* **OpenCode** uses the [system theme](https://opencode.ai/docs/themes/) in `~/.config/opencode/cli.json`. It uses the terminal palette when OpenCode can read it.
* **tmux** uses `bg=default` for its status bar, matching the terminal background while accent pills stay colored.
* **btop** runs with truecolor enabled, `theme_background = false`, and the local `rose-pine-glass` palette (`~/.config/btop/themes/rose-pine-glass.theme`).
* **Helix** uses the custom transparent `rose_pine_glass` theme (inheriting official `rose_pine`); **Neovim** uses `rose-pine` with transparent sidebars and floats.
* **bat** uses the official `rose-pine` theme for `cat`/`catp` and pages, matching the shell syntax colors.
* **git/delta** uses the `rose-pine` syntax theme with transparent diff lines and Rosé Pine accents.
* **Fastfetch** shows the system summary in a rounded box with Rosé Pine accents.

### Matching other terminal tools

The installer adds the following theme files. Restart an open application after changing its settings.

| Tool | Theme and behavior |
| --- | --- |
| [Yazi](https://yazi-rs.github.io/docs/configuration/theme/) | [theme.toml](yazi/theme.toml) uses Kitty’s background and the bat theme for code previews. |
| Lazygit | [config.yml](lazygit/config.yml) uses Rosé Pine borders, selections, and delta diffs. If you already have a config, merge its `gui.theme` and `git.diffRenderers` sections into yours. |
| [Codex CLI](https://developers.openai.com/codex/cli/slash-commands/) | The [bat syntax theme](bat/themes/rose-pine.tmTheme) is installed as `~/.codex/themes/kaze-nocturne.tmTheme`. Choose it in `/theme` or set `theme = "kaze-nocturne"` under `[tui]` in `~/.codex/config.toml`. This controls code highlighting. |
| [Claude Code](https://code.claude.com/docs/en/terminal-config) | Choose **Kaze Nocturne** in `/theme`. The [custom theme](claude/themes/kaze-nocturne.json) sets prompt, text, selection, and diff colors. |

The installer preserves existing Codex and Claude preferences. These custom palettes stay fixed when you switch Kitty themes. OpenCode’s system theme can adapt to the terminal palette.

## Shell & CLI Features

* **Interactive Tab Completion (`fzf-tab`)**: Press `Tab` on `cd`, `git`, or flags to open floating fuzzy search popups with live directory and syntax previews.
* **Neovim Scrollback Pager**: Press `Ctrl+Shift+S` to dump terminal history directly into Neovim with full colors, search (`/`), and visual selection (`q` exits).
* **Smart Tab Bar**: Rosé Pine tabs use short app/folder names; editor tabs show the current project folder. The bar stays visible with one tab and shows numbers when you open a second tab.
* **Seamless Remote SSH (`kssh`)**: Use `kssh user@host` (or `kitten ssh`) to automatically sync Kitty terminfo and enable clipboard forwarding on remote machines.
* **[Fastfetch](#fastfetch-layouts)** — Run `ff` to repeat the startup summary. In Zsh with Kitty remote control, `ffw` opens live Fastfetch in a new tab. Bash uses Fastfetch’s live watch mode.
* **Command search** — Press `Alt+S` and choose `tree` or `tree -a` to paste it at the prompt. Press Enter to run it.
* **Files and editors** — Run `yazi` to browse files in the terminal. If Zed is installed, `zed .` opens the current folder and `zed notes.txt` opens a file. The terminal editor remains Neovim.
* **Monitoring** — Use `btop` to see system activity and `nvtop` to check which processes use the GPUs.
* **Directory trees** — `tree` shows two levels with icons. `tree -a` shows three levels, including hidden files. To view another folder, use `tree Downloads` or `tree -a Downloads`. Both Bash and Zsh use `eza` for these commands.
* **Colorful CLI & Repo Tools** — `cat` (`bat -pp`) and `catp` (`bat`) syntax-highlight files, `ls`/`ll`/`la` use `eza` with icons, `grep`/`diff`/`ip` enable color by default, `grc` colorizes system commands (`df`, `free`, `ps`, `ping`, etc.), `of` runs `onefetch` for git repo summaries, and `lolcat` adds rainbow output.
* **Inline Image & Media Rendering**: Use `icat <image>` or `img <image>` to render high-res images directly in the terminal, or click any image link to preview in an overlay.
* **Project workspaces** — Press `Alt+P` to choose a Git checkout or run `dev` in any directory. The [session](kitty/sessions/dev.session) opens Neovim, Zsh and btop in tabs 1, 2 and 3 respectively. See [project search settings](README.md#project-workspaces) to customize where the picker looks.
* **Extra Kittens**: `kgrep <pattern>` runs ripgrep with clickable links (`kitten hyperlinked_grep`), and `kclip <file>` copies text or images to the system clipboard (`kitten clipboard`).

## Helix Editor (`hx`)

Launch `helix` or `hx`, depending on your distribution. The editor inherits Kitty’s background and shows relative line numbers and Git changes in the gutter.

| Shortcut | Action |
| --- | --- |
| `Tab` / `Shift+Tab` | Next / previous buffer tab |
| `Ctrl+S` | Quick save (Normal, Insert, Select modes) |
| `Ctrl+Q` | Quick quit (`:q`) |
| `Esc` | Clear multiple cursors & collapse selection |
| `Space + w` | Save current file |
| `Space + q` | Quit |
| `Space + x` | Close current buffer tab (`:buffer-close`) |
| `Space + f` | Fuzzy file search across project |
| `Space + /` | Global regex search across all files |
| `Space + b` | Interactive open buffer picker |
| `Space + y` / `Space + p` | Copy to / paste from system clipboard |
| `Space + g` | Launch floating **Lazygit** inside Kitty |
| `Space + r` | Reload current buffer from disk |
| `Ctrl+H/J/K/L` | Jump directly between split windows |
| `Alt+J` / `Alt+K` | Move line or selected block down / up |
| `j` / `k` | Move by visual line (smooth on wrapped text) |
| `n` / `N` | Next / previous search match (auto-centered) |
| `Ctrl+/` | Toggle line comment |

* **Inline Diagnostics**: Warnings and errors appear in dim italics directly next to your cursor line.
* **Instant System Clipboard**: `<space>y` copies selection to Wayland clipboard; `<space>p` pastes.
* **Auto-centered Search**: Searching automatically aligns matches in the vertical center of your screen.
* **Smart Tab Bar**: Buffer tabs appear cleanly when 2+ files are open.

## Backups

Restore the latest install backup with `./uninstall.sh --restore-latest`. Any existing files replaced during restore are saved under `~/.config/kitty-setup-restore-snapshots/`. To remove setup files that still match the repository, run `./uninstall.sh` in a terminal and confirm.
