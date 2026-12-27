#!/usr/bin/env python3
"""Rosé Pine Powerline tabs with folder labels, shortcut numbers and status badges."""
import configparser
import json
import os
import re
from kitty import borders, tab_bar
from kitty.fast_data_types import get_boss, pt_to_px, wcswidth
from kitty.tab_bar import as_rgb

try:
    from kitty.tab_bar import truncate_line
except ImportError:
    # Kitty 0.48 ships the cell-width helper but lacks truncate_line.
    from kitty.fast_data_types import truncate_point_for_length

    def truncate_line(title, width):
        end = truncate_point_for_length(title, width - 1)
        return title[:end] + '…'


def kde_frame_radius():
    """Read Rounded Setup's logical window radius once per config load."""
    if 'KDE' not in os.environ.get('XDG_CURRENT_DESKTOP', '').split(':'):
        return None
    directory = os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config')
    config = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        config.read(os.path.join(directory, 'kwinrc'), encoding='utf-8')
        section = config['Round-Corners']
        radius = section.getint('Size', fallback=20)
    except (configparser.Error, KeyError, ValueError):
        return None
    try:
        rule = json.loads(section.get('AppRules', '{}')).get('kitty', {})
        override = rule.get('radius')
        if type(override) is int and override >= 0:
            radius = override
    except (ValueError, AttributeError):
        pass
    return min(radius, 100) if radius >= 0 else None


def install_window_frame():
    # Kitty shares the tab bar's margin rectangles with every tab's border
    # renderer. Add one rounded rectangle here, outside the pane layout.
    update = getattr(tab_bar.TabBar, 'update_blank_rects', None)
    border = getattr(borders, 'Border', None)
    if update is None or not hasattr(border, 'radius') or not hasattr(border, 'thickness'):
        return  # Older Kitty versions can still draw the tabs.

    # A config reload executes this module again in the same interpreter.
    original = getattr(update, '_kaze_original', update)
    kde_radius = kde_frame_radius()

    def update_with_frame(self, central, tab_bar, vw, vh):
        original(self, central, tab_bar, vw, vh)
        if not getattr(self, 'draw_func_is_custom', False):
            return
        # KWin uses logical pixels (96 per inch), Kitty's frame uses device pixels.
        radius = 24 if kde_radius is None else pt_to_px(kde_radius * 72 / 96, self.os_window_id)
        radius = min(radius, vw // 2, vh // 2)
        if radius > 0:
            # render=False skips the solid fill and keeps the rounded stroke.
            frame = border(0, 0, vw, vh, borders.BorderColor.active,
                           render=False, radius=radius, thickness=1)
            self.blank_rects += (frame,)

    update_with_frame._kaze_original = original
    tab_bar.TabBar.update_blank_rects = update_with_frame


install_window_frame()


ICON_MAP = {
    'zsh': '󰉋', 'bash': '󰉋', 'fish': '󰉋', 'sh': '󰉋',
    'nvim': '', 'vim': '', 'helix': '󰈺', 'hx': '󰈺',
    'nano': '󰏫', 'micro': '󰏫', 'emacs': '',
    'git': '󰊢', 'lazygit': '󰊢', 'gh': '󰊢', 'tig': '󰊢',
    'btop': '󰄯', 'htop': '󰄯', 'top': '󰄯', 'nvtop': '󰄯',
    'fastfetch': '󰄛',
    'codex': '󰆍', 'opencode': '󰆍', 'claude': '󰆍', 'gemini': '󰆍', 'agy': '󰆍',
    'ssh': '󰣀', 'mosh': '󰣀',
    'docker': '󰡨', 'podman': '󰡨', 'kubectl': '󰡨', 'k9s': '󰡨',
    'python': '', 'pytest': '', 'uv': '', 'pip': '',
    'node': '󰎙', 'bun': '󰎙', 'deno': '󰎙', 'npm': '󰎙',
    'cargo': '', 'rustc': '', 'go': '',
    'yazi': '󰉋', 'ranger': '󰉋', 'lf': '󰉋', 'mc': '󰉋',
    'tmux': '', 'man': '󰈙', 'less': '󰈙', 'bat': '󰈙',
}

HOME = os.path.expanduser('~')
SHELLS = frozenset(('zsh', 'bash', 'fish', 'sh', 'dash', 'ksh', 'nu', 'elvish'))
EDITORS = frozenset(('nvim', 'vim', 'helix', 'hx', 'nano', 'micro', 'emacs'))
WRAPPERS = frozenset(('sudo', 'doas', 'env', 'time', 'nice', 'nohup', 'watch'))
RUNNERS = frozenset(('node', 'bun', 'deno', 'python', 'npx', 'uv'))
AGENT_TOOLS = frozenset(('codex', 'opencode', 'claude', 'gemini', 'agy'))
SSH_ARG_FLAGS = frozenset('bcDEeFIiJLlmOopQRSWw')
EXE_ALIASES = {
    'nodejs': 'node',
    'vi': 'vim',
    'lg': 'lazygit',
    'batcat': 'bat',
}


def normalize_exe(name):
    exe = os.path.basename((name or '').strip()).lower()
    if exe.startswith('-') and exe[1:] in SHELLS:
        return exe[1:]  # Login shells use argv[0] such as -zsh.
    if not exe:
        return ''
    if exe in EXE_ALIASES:
        return EXE_ALIASES[exe]
    if re.fullmatch(r'python(?:\d+(?:\.\d+)*)?', exe):
        return 'python'
    return exe


def folder_name(cwd):
    if not cwd:
        return '~'
    norm = os.path.normpath(cwd)
    if norm == HOME:
        return '~'
    if norm == '/':
        return '/'
    return os.path.basename(norm) or '/'


def build_badges(tab):
    win_badge = f' 󰖲{tab.num_windows}' if tab.num_windows > 1 else ''
    layout_badge = ' 󰖯' if tab.layout_name == 'stack' else ''
    alert_badge = ' ' if tab.needs_attention else (' ●' if tab.has_activity_since_last_focus else '')
    return f'{win_badge}{layout_badge}{alert_badge}'


def get_foreground_cmdline(tab_obj):
    try:
        win = tab_obj.active_window
        procs = win.child.foreground_processes if win and win.child else None
        if procs:
            newest = max(procs, key=lambda p: p.get('pid', 0))
            return newest.get('cmdline') or []
    except Exception:
        pass
    return []


def unwrap_cmdline(cmdline):
    idx = 0
    while idx < len(cmdline):
        token = normalize_exe(cmdline[idx])
        if token not in WRAPPERS:
            break
        idx += 1
        while idx < len(cmdline):
            arg = cmdline[idx]
            if arg.startswith('-') or (token == 'env' and '=' in arg and not arg.startswith('/')):
                idx += 1
                continue
            break
    return cmdline[idx:]


def extract_ssh_target(args):
    skip_next = False
    for arg in args:
        if skip_next:
            skip_next = False
            continue
        if arg.startswith('-') and len(arg) > 1:
            if len(arg) == 2 and arg[1] in SSH_ARG_FLAGS:
                skip_next = True
            continue
        host = arg.split('@')[-1]
        return host or arg
    return ''


def detect_runner_tool(runner, args):
    i = 0
    while i < len(args):
        arg = args[i]
        if runner == 'python' and arg == '-m' and i + 1 < len(args):
            mod = args[i + 1].split('.')[0].lower()
            return mod if mod in ICON_MAP else args[i + 1].split('.')[-1]
        if arg.startswith('-'):
            i += 1
            continue
        candidate = os.path.basename(arg).lower()
        for ext in ('.py', '.js', '.mjs', '.cjs', '.ts'):
            if candidate.endswith(ext):
                candidate = candidate[:-len(ext)]
                break
        if candidate in ICON_MAP or candidate in AGENT_TOOLS:
            return candidate
        break
    return runner


def resolve_app_and_label(exe_lower, cmdline, raw_title, cwd):
    unwrapped = unwrap_cmdline(cmdline)
    cmd_exe = normalize_exe(unwrapped[0]) if unwrapped else ''
    app = cmd_exe or exe_lower

    if app in ('ssh', 'mosh'):
        target = extract_ssh_target(unwrapped[1:])
        return ICON_MAP[app], target or app

    if app in SHELLS or (not app and not raw_title):
        return '󰉋', folder_name(cwd)

    if app in EDITORS:
        folder = folder_name(cwd)
        return ICON_MAP[app], (folder if folder not in ('~', '/') else app)

    if app in RUNNERS and len(unwrapped) > 1:
        tool = detect_runner_tool(app, unwrapped[1:])
        if tool != app and tool not in AGENT_TOOLS:
            return ICON_MAP.get(tool, ICON_MAP.get(app, '󰆍')), tool
        app = tool

    # Prefer the foreground command over a title containing another tool's name.
    if app not in ICON_MAP or app in RUNNERS:
        for agent in AGENT_TOOLS:
            if agent in exe_lower or re.search(rf'\b{agent}\b', raw_title, re.I):
                app = agent
                break

    if app in AGENT_TOOLS:
        folder = folder_name(cwd)
        label = f'{app} · {folder}' if cwd and folder != app else app
        return ICON_MAP[app], label

    if app in ICON_MAP:
        return ICON_MAP[app], app

    if raw_title.startswith('~') or raw_title.startswith('/'):
        return '󰉋', folder_name(os.path.expanduser(raw_title))

    cmd_token = raw_title.split()[0] if raw_title else ''
    fallback = app or normalize_exe(cmd_token) or raw_title or folder_name(cwd)
    return ICON_MAP.get(fallback, '󰉋'), fallback


def get_tab_title(tab):
    boss = get_boss()
    tab_obj = boss.tab_for_id(tab.tab_id) if boss else None

    if tab_obj and tab_obj.name:
        name = tab_obj.name.strip()
        icon = ICON_MAP.get(name.lower())
        return f'{icon} {name}' if icon else name

    cwd = ''
    exe = ''
    cmdline = []
    if tab_obj:
        try:
            cwd = tab_obj.get_cwd_of_active_window() or ''
        except Exception:
            pass
        try:
            exe = tab_obj.get_exe_of_active_window() or ''
        except Exception:
            pass
        cmdline = get_foreground_cmdline(tab_obj)

    raw_title = (tab.title or '').strip()
    icon, label = resolve_app_and_label(normalize_exe(exe), cmdline, raw_title, cwd)
    return f'{icon} {label}'


def fit_title(tab, number, available):
    # Keep the shortcut visible even when several tabs share a working directory.
    if number and available <= len(number) + 2:
        return number[:available]

    prefix = f'{number} ' if number else ''
    title = prefix + get_tab_title(tab)
    badges = build_badges(tab)
    # Reserve space for badges only if there is still room for the icon and text.
    if available - wcswidth(badges) < len(prefix) + 3:
        badges = ''
    limit = available - wcswidth(badges)
    if wcswidth(title) > limit:
        title = truncate_line(title, limit)
    return title + badges


def tab_background(tab):
    # Keep tab fills outside transparent_background_colors. Kitty composites
    # cell backgrounds from that list, while it draws arrow glyphs as foreground.
    return as_rgb(0xebbcba if tab.is_active else 0x2a273f)


def draw_tab(draw_data, screen, tab, before, max_tab_length, index, is_last, extra_data):
    bg = tab_background(tab)
    fg = as_rgb(0x191724 if tab.is_active else 0xc4a7e7)
    width = max(1, max_tab_length)
    arrow = width >= 3
    leading_notch = index == 1 and width >= 8
    inner_pad = 1 if width >= 6 else 0
    available = width - int(arrow) - int(leading_notch) - 2 * inner_pad
    if draw_data.max_tab_title_length:
        available = min(available, draw_data.max_tab_title_length)

    number = str(index) if index > 1 or not is_last else ''
    content = fit_title(tab, number, available)

    if leading_notch:
        # Draw the colored part of the notch over the transparent bar.
        screen.cursor.bg = 0
        screen.cursor.fg = bg
        screen.draw('🭨')
    screen.cursor.bg = bg
    screen.cursor.fg = fg
    screen.cursor.bold = tab.is_active
    screen.draw(f'{" " * inner_pad}{content}{" " * inner_pad}')
    if arrow:
        next_tab = extra_data.next_tab
        # An unset background inherits the tab bar's transparency.
        screen.cursor.bg = 0 if next_tab is None else tab_background(next_tab)
        # A filled arrow would disappear between two inactive tabs.
        if screen.cursor.bg != bg:
            screen.cursor.fg = bg
            screen.draw('')
        else:
            screen.draw('')
    return screen.cursor.x
