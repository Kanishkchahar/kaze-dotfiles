"""Alt+S command search. Only the calling shell can edit the prompt."""

import fcntl
import json
import os
import subprocess
import sys
import tempfile
import textwrap
from contextlib import suppress
from pathlib import Path

STATE = (
    Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state") / "yoru/commands"
)
MINT, ICE, BLUE, LILAC = "62f3ce", "9ccfd8", "79cfff", "c4a7e7"
GOLD, ROSE, GRAY, WHITE, LINE = "ffc179", "ebbcba", "acaac4", "f5f3ff", "645e80"
ICONS = {
    "Git": ("󰊢", ROSE),
    "Files": ("󰉋", LILAC),
    "Docker": ("󰡨", BLUE),
    "System": ("󰍛", ICE),
    "Kitty UI": ("", LILAC),
    "Search": ("", MINT),
    "Kubernetes": ("󱃾", BLUE),
    "Custom Alias": ("󰘳", GRAY),
}
# Examples are text. Never evaluate a command or a shell alias to preview it.
EXAMPLES = {
    "gs": [
        "gs -sb           Short view with branch",
        "gs --short       Compact file list",
    ],
    "ga": ["ga README.md", "ga -p"],
    "gc": ["gc -m 'Update the guide'"],
    "gp": ["gp --dry-run"],
    "gl": ["gl -10", "gl -- src/"],
    "gd": ["gd --stat", "gd -- README.md"],
    "gco": ["gco main"],
    "gb": ["gb -a", "gb --show-current"],
    "ls / ll / la": ["ls src/", "ll", "la"],
    "tree": [
        "tree src         Inspect a directory",
        "tree -a          Include hidden files",
    ],
    "tree -a": ["tree -a src", "tree -a .config"],
    "yazi": ["yazi ~/Downloads"],
    "zed <file>": ["zed README.md"],
    "catp <file>": ["catp README.md"],
    "z <folder>": ["z projects"],
    "dev <folder>": ["dev .", "dev ~/Projects/aurora"],
    "kitty-project": ["kitty-project ~/Projects/aurora"],
    "rg <query>": ["rg -n 'TODO' src", "rg -i 'warning'"],
    "fd <name>": ["fd README", "fd -e py"],
    "fzf": ["git ls-files | fzf"],
    "tldr <cmd>": ["tldr git-status"],
    "apropos <word>": ["apropos archive"],
    "dps": ["dps --filter status=running"],
    "dpsa": ["dpsa --last 5"],
    "di": ["di --digests"],
    "dex <c> sh": ["dex web sh"],
    "dlog <c>": ["dlog web"],
    "dc": ["dc ps"],
    "k": ["k get namespaces"],
    "kgp": ["kgp -A"],
    "kgs": ["kgs -n default"],
    "kdp <pod>": ["kdp web"],
    "kl <pod>": ["kl web --tail=50"],
    "sc <svc>": ["sc status sshd"],
    "scs <svc>": ["scs sshd"],
    "scu <svc>": ["scu list-units"],
    "jc": ["jc -u sshd"],
    "btop": ["btop --help"],
    "nvtop": ["nvtop --help"],
}
SAMPLES = {
    "gs": (
        "gs -sb",
        [
            ("## main...origin/main", LILAC),
            ("M    src/dashboard.py", MINT),
            (" M   README.md", GOLD),
            ("??   tests/test_dashboard.py", ROSE),
        ],
    ),
    "tree": (
        "tree src",
        [
            ("src", LILAC),
            ("├── dashboard.py", WHITE),
            ("├── icons/", LILAC),
            ("│   └── moon.svg", WHITE),
            ("└── main.py", WHITE),
        ],
    ),
    "tree -a": (
        "tree -a src",
        [("src", LILAC), ("├── .env.example", GRAY), ("└── main.py", WHITE)],
    ),
    "rg <query>": (
        "rg -n 'TODO' src",
        [("src/main.py", LILAC), ("18:    # TODO add keyboard navigation", WHITE)],
    ),
}


def ink(text, color):
    r, g, b = bytes.fromhex(color)
    return f"\033[38;2;{r};{g};{b}m{text}\033[0m"


def catalog(rows):
    commands = {}
    for raw in rows:
        fields = raw.rstrip("\n").split(" | ", 2)
        if len(fields) != 3:
            continue
        category, name, desc = (field.strip() for field in fields)
        if not name or category not in ICONS or not name.isprintable():
            continue
        desc = "".join(c if c.isprintable() else " " for c in desc)
        commands.setdefault(name, (category, desc))
    return commands


def read_names(kind):
    try:
        data = json.loads((STATE / kind).read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [s for s in data if isinstance(s, str)]
    except FileNotFoundError:
        if kind == "favorites":
            return ["gs", "tree", "rg <query>"]
    except (OSError, ValueError):
        pass
    return []


def save(kind, name):
    if kind == "recent" and os.getenv("YORU_COMMAND_HISTORY") == "0":
        return
    tmp = None
    try:
        STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
        with (STATE / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            names = read_names(kind)
            if kind == "favorites" and name in names:
                names.remove(name)
            else:
                names = [name] + [n for n in names if n != name]
            with tempfile.NamedTemporaryFile(dir=STATE, delete=False) as file:
                tmp = Path(file.name)
                file.write(
                    json.dumps(names[:10] if kind == "recent" else names).encode()
                )
            tmp.replace(STATE / kind)
    except OSError:
        if tmp:
            with suppress(OSError):
                tmp.unlink(missing_ok=True)
        if kind == "favorites":
            print("Could not save favorites.", file=sys.stderr)


def listing(commands):
    stars = read_names("favorites")
    recent = [] if os.getenv("YORU_COMMAND_HISTORY") == "0" else read_names("recent")
    lines = []
    for name in dict.fromkeys(stars + recent + list(commands)):
        if name not in commands:
            continue
        cat, desc = commands[name]
        icon, color = ICONS[cat]
        mark = (
            ink("", GOLD)
            if name in stars
            else ink("󰥔", MINT)
            if name in recent
            else ink("·", GRAY)
        )
        # The preview helper only receives a hex key, never an alias expansion.
        lines.append(
            name.encode().hex()
            + "\t  "
            + mark
            + f"   {name:<22}"
            + ink(icon + "  " + cat, color)
            # Descriptions stay searchable but only surface in a wide list
            # when the preview is hidden or the terminal is very wide.
            + " " * (64 - len(cat))
            + ink(desc, GRAY)
        )
    return "\n".join(lines) + "\n"


def preview(name, category, desc):
    width = max(12, int(os.getenv("FZF_PREVIEW_COLUMNS", "55")) - 5)

    def emit(text, color=WHITE):
        for part in textwrap.wrap(text, width=width):
            print("  " + ink(part, color))

    shortcut = category == "Kitty UI"
    emit("❯  " + name, MINT)
    emit("─" * width, LINE)
    usage, sep, help_text = desc.partition(" — ")
    if category == "Custom Alias":
        emit("Shell alias")
        usage = desc.removeprefix("alias ")
    else:
        emit(help_text if sep else desc)
    print()
    if shortcut:
        emit("SHORTCUT", BLUE)
        emit(name, LILAC)
    elif category == "Custom Alias" or (
        sep and usage != name and category in ("Git", "Docker", "Kubernetes", "System")
    ):
        emit("ALIAS", BLUE)
        emit(name.split()[0] + "   →   " + usage, LILAC)
    else:
        emit("USAGE", BLUE)
        emit(name, LILAC)
    if name in EXAMPLES:
        print()
        emit("EXAMPLES", BLUE)
        for example in EXAMPLES[name]:
            emit(example)
    if name in SAMPLES:
        command, lines = SAMPLES[name]
        print()
        emit("SAMPLE OUTPUT   ·   " + command, BLUE)
        for text, color in lines:
            emit(text, color)
    print()
    emit("─" * width, LINE)
    emit(
        "Enter   Show shortcut" if shortcut else "Enter   Insert at prompt for editing",
        ICE,
    )


def pick(commands, query):
    if not commands:
        return
    helper = 'python3 -I "$YORU_PICKER"'
    opts = [
        "fzf",
        "--ansi",
        "--no-multi",
        "--no-hscroll",
        "--ellipsis= ",
        "--delimiter=\t",
        "--with-nth=2..",
        "--layout=reverse",
        "--height=90%",
        "--min-height=16",
        "--margin=0",
        "--padding=0,1",
        "--border=rounded",
        "--border-label=  Y O R U   /   COMMANDS     Alt+S  ",
        "--border-label-pos=3",
        "--prompt=     Find  ›  ",
        "--highlight-line",
        "--pointer=❯",
        "--gutter= ",
        "--info=inline-right",
        "--separator=─",
        "--header=  "
        + ink("  Favorites", GOLD)
        + "     "
        + ink("󰥔  Recent", MINT)
        + "   "
        + ink("Category", GRAY),
        "--footer=  ↑↓ Move   Ctrl+F Star   Enter Insert   Esc Back",
        f"--bind=ctrl-f:reload-sync({helper} star {{1}}),ctrl-/:toggle-preview",
        f"--preview={helper} preview {{1}}",
        "--preview-window=right:50%:border-left:noinfo:<44(down:55%:border-top:noinfo)",
        (
            "--color=bg:-1,bg+:#514071,preview-bg:-1,gutter:-1,fg:#e0def4,fg+:#ffffff:bold,"
            "prompt:#62f3ce,pointer:#62f3ce,info:#acaac4,border:#908caa,label:#62f3ce,"
            "header:#c4a7e7,footer:#9ccfd8,separator:#645e80,hl:#f6c177,hl+:#ffda88:bold"
        ),
        "--query=" + query,
    ]
    # Private, short-lived metadata for fzf's preview and reload subprocesses.
    with tempfile.TemporaryDirectory(prefix="yoru-commands-") as folder:
        filename = Path(folder) / "catalog.json"
        filename.write_text(json.dumps(commands))
        env = {
            **os.environ,
            "YORU_PICKER": str(Path(__file__).resolve()),
            "YORU_COMMANDS": str(filename),
        }
        result = subprocess.run(
            opts,
            input=listing(commands),
            text=True,
            stdout=subprocess.PIPE,
            env=env,
            check=False,
        )
    if result.returncode == 2:
        # Older fzf releases may not recognize the layout options.
        result = subprocess.run(
            ["fzf", "--no-multi", "--query=" + query, "--prompt=Command > "],
            input="\n".join(commands) + "\n",
            text=True,
            stdout=subprocess.PIPE,
            check=False,
        )
        if result.returncode:
            return
        name = result.stdout.rstrip("\n")
    elif result.returncode == 0 and result.stdout:
        try:
            name = bytes.fromhex(result.stdout.split("\t", 1)[0]).decode()
        except ValueError:
            return
    else:
        return
    if name in commands:
        category, desc = commands[name]
        save("recent", name)
        print(f"{category} | {name} | {desc}")


def main():
    mode = sys.argv[1]
    if mode == "pick":
        pick(catalog(sys.stdin), sys.argv[2])
        return
    commands = json.loads(Path(os.environ["YORU_COMMANDS"]).read_text())
    name = bytes.fromhex(sys.argv[2]).decode()
    if mode == "preview" and name in commands:
        preview(name, *commands[name])
    elif mode == "star":
        if name in commands:
            save("favorites", name)
        print(listing(commands), end="")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, BrokenPipeError):
        pass
