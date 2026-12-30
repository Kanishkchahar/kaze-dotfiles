# Yoru Dotfiles · Quick reference

[Preview the workspace and install Yoru](README.md#install) on Arch Linux or Fedora. Run `./install.sh --dry-run` from the checkout to see what would change. The installer offers to change your login shell to Zsh. Use `--yes` only if you want to accept all prompts. Backups live in `~/.config/kitty-setup-backups/`.

## Kitty

Kitty uses a neutral charcoal background (`#121212`) at 92% opacity, bright text (`#f5f5f5`), and Rosé Pine accents. Each pane has 20 pt of padding on the left and right. Kitty draws dividers only between split panes, leaving the outer corners and outline to the desktop compositor.

Press `Ctrl+Shift+A`, release it, then press `M` or `L` to adjust opacity, `D` to restore 92%, or `1` for a solid background.

New Kitty windows start at 150 columns × 37 rows. The Arch and Fedora installers provide **JetBrainsMono Nerd Font Mono**, configured at 13 pt with normal line spacing and a slashed zero. Starship uses a warm rose/gold prompt.

The centered tab bar stays visible even with one tab. Shell tabs show the current folder, and tools like Codex show the app and folder together (`codex · aurora`). Open a second tab to see tab numbers. The active tab stays pink. Inactive tabs cycle through six colors by position, alternating lighter and darker shades to make the arrows easier to see. Press `Ctrl+Shift+Alt+T` to set a custom name or clear it to restore automatic naming.

| Shortcut | Action |
| --- | --- |
| `Alt+P` | Search projects at the Bash or Zsh prompt |
| `Alt+S` | Search commands and shortcuts |
| `Ctrl+Shift+Enter` | Horizontal split |
| `Ctrl+Shift+-` | Vertical split |
| `Ctrl+Shift+H/J/K/L` | Move between panes |
| `Ctrl+Shift+Z` | Toggle stacked layout for the current pane |
| `Ctrl+Shift+Alt+Z` | Cycle layouts |
| `Ctrl+Shift+T` | New tab |
| `Ctrl+Shift+Alt+T` | Rename the current tab |
| `Ctrl+Shift+W` | Close tab |
| `Alt+1..9` | Switch to tab |
| `Ctrl+=` | Increase font size |
| `Ctrl+-` | Decrease font size |
| `Ctrl+Shift+F5` | Reload Kitty config |
| `Ctrl+Shift+S` / `Ctrl+Shift+F8` | Open terminal scrollback in Neovim (press `q` to exit) |
| `Ctrl+Shift+F10` | Open the theme switcher |
| `Ctrl+Shift+F` | Aesthetic floating FZF file finder overlay |
| `Ctrl+Shift+Alt+G` | Show last command output in a pager |
| `Ctrl+Shift+U` | Pick a URL from terminal output |
| `Ctrl+Shift+E` | Pick a path and open it in Neovim |
| `Ctrl+Shift+A > M/L` | Increase / decrease background opacity |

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

Run `ff` to let [the shell helper](shell/common.sh) choose a layout. To force a layout, pass its config file directly.

| Columns | Layout | Command |
| --- | --- | --- |
| 110 or more | Full | `ff --config ~/.config/fastfetch/config.jsonc` |
| 60–109 | Compact | `ff --config ~/.config/fastfetch/config-compact.jsonc` |
| Below 60 | Minimal | `ff --config ~/.config/fastfetch/config-minimal.jsonc` |

## Terminal motion

The rose cursor trail fades within 320 ms. The cursor fades in and out while idle and stops blinking after 12 seconds. The silent bell fades over 180 ms. For an optional pane highlight and smoother cursor trail, install `shader-slang` on Arch, uncomment `custom_shaders kaze-motion` in `~/.config/kitty/kitty.conf` and press `Ctrl+Shift+F5`.

## Arch updates

| Command | Action |
| --- | --- |
| `update` | Open the menu. Use arrows or `j` and `k`, press Enter to select, or `q` to quit |
| `update --list` | Check Arch, AUR and Flatpak together without installing packages |
| `update --full --dry-run --yes` | Preview maintenance steps without applying updates |
| `update --no-animation` | Turn off updater motion for this run |

The menu wave rests after three seconds. During background checks and maintenance, a wave and timer show activity. Kitty’s progress bar counts completed steps. Set `ANIMATIONS=false` in `~/.config/update-system.conf` to keep the updater static.

Use `NO_COLOR=1 update` for plain output and `update --help` for available actions. The [updater](bin/update) checks sources in parallel and applies package changes in sequence.

### AMD monitoring

Run `amdgpu_top` for the full interface or `amdgpu_top --smi` for a compact view. The [launcher](bin/amdgpu_top) defaults to dark mode and respects `--light` and `--dark`. Press `T` in the full interface to switch modes. The launcher prefers `/usr/bin/amdgpu_top` and also accepts `~/.local/lib/kitty-setup/amdgpu_top`. Update a user-local binary separately.

## KDE themes

Run `./install.sh --all` in the checkout to install the terminal setup and apply the repository’s KDE themes together. Preview with `./install.sh --all --dry-run`. The [Dolphin style](dolphin/README.md) has opaque, resizable panels. Press **F9** for Places and **F11** for Information. If the installer adds a Qt plugin path, sign out and back in.

The installer deploys **Yoru Line** to `~/.local/share/icons/Yoru-Line`. It includes matching headphone artwork for Bluetooth headset devices such as Cosmobuds.

For an icon update alone, run `./install.sh --icons-only`. It keeps the current theme selection and skips the terminal and package setup. On Plasma, the installer uses `busctl` to refresh the icons and desktop items when Yoru Line is selected. If you installed outside the desktop session, focus the desktop and press **F5** to refresh it.

## Theme & Transparency

The terminal uses a charcoal background and Rosé Pine accents. Applications handle their backgrounds and syntax colors separately.

* **OpenCode** uses the [system theme](https://opencode.ai/docs/themes/) in `~/.config/opencode/cli.json`. It uses the terminal palette when OpenCode can read it.
* **tmux** uses `bg=default` for its status bar, matching the terminal background while accent pills stay colored.
* **btop** runs with truecolor enabled, `theme_background = false`, and the local `rose-pine-glass` palette (`~/.config/btop/themes/rose-pine-glass.theme`).
* **Helix** uses the custom transparent `rose_pine_glass` theme (inheriting official `rose_pine`); **Neovim** uses `rose-pine` with transparent sidebars and floats.
* **bat** uses the official `rose-pine` theme for `cat`/`catp` and pages, matching the shell syntax colors.
* **git/delta** uses the `rose-pine` syntax theme with transparent diff lines and Rosé Pine accents.
* **Fastfetch** cards and gradients use Rosé Pine colors for both wide and compact layouts.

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
* **Smart Fastfetch Dashboard (`ff` / `ffw`)**: Shell launch and `ff` adapt to [terminal width](#fastfetch-layouts). In Zsh, `ffw` opens a live-updating Fastfetch split while keeping keyboard focus in your current shell; Bash uses Fastfetch's live watch mode.
* **Command search** — Press `Alt+S` and choose `tree` or `tree -a` to paste it at the prompt. Press Enter to run it.
* **Files and editors** — Run `yazi` to browse files in the terminal. If Zed is installed, `zed .` opens the current folder and `zed notes.txt` opens a file. The terminal editor remains Neovim.
* **Monitoring** — Use `btop` to see system activity and `nvtop` to check which processes use the GPUs.
* **Directory trees** — `tree` shows two levels with icons. `tree -a` shows three levels, including hidden files. To view another folder, use `tree Downloads` or `tree -a Downloads`. Both Bash and Zsh use `eza` for these commands.
* **Colorful CLI & Repo Tools** — `cat` (`bat -pp`) and `catp` (`bat`) syntax-highlight files, `ls`/`ll`/`la` use `eza` with icons, `grep`/`diff`/`ip` enable color by default, `grc` colorizes system commands (`df`, `free`, `ps`, `ping`, etc.), `of` runs `onefetch` for git repo summaries, and `lolcat` adds rainbow output.
* **Inline Image & Media Rendering**: Use `icat <image>` or `img <image>` to render high-res images directly in the terminal, or click any image link to preview in an overlay.
* **Project workspaces** — Press `Alt+P` to choose a Git checkout or run `dev` in any directory. The [session](kitty/sessions/dev.session) opens Neovim and Zsh together, with btop on the second tab. See [project search settings](README.md#project-workspaces) to customize where the picker looks.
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
