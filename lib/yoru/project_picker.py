"""Display a searchable project list and inspect only the current selection."""

import os
import subprocess
import sys
import tempfile
import unicodedata
from contextlib import suppress
from pathlib import Path

HOME = Path.home()
STATE = Path(os.getenv("XDG_STATE_HOME") or HOME / ".local/state") / "yoru/projects"
MINT, BLUE, PURPLE, GOLD, WHITE, DIM, RED = (
    "62f3ce",
    "79cfff",
    "b49aff",
    "ffc179",
    "f5f3ff",
    "acaac4",
    "ff819f",
)


def clean(value):
    return "".join(
        c if c.isprintable() or unicodedata.category(c) == "Co" else " " for c in value
    )


def fit(text, n):
    w = 0
    for i, ch in enumerate(text):
        w += (
            0
            if unicodedata.combining(ch)
            else 2
            if unicodedata.east_asian_width(ch) in "WF"
            else 1
        )
        if w > n:
            return text[: max(0, i - 1)] + "…"
    return text.ljust(len(text) + n - w)


def ink(text, color):
    r, g, b = bytes.fromhex(color)
    return f"\033[38;2;{r};{g};{b}m{text}\033[0m"


def history():
    try:
        return [p for p in STATE.read_bytes().split(b"\0") if p][:10]
    except OSError:
        return []


def remember(path):
    if os.getenv("YORU_PROJECT_HISTORY") == "0":
        return
    path = os.fsencode(path)
    tmp = None
    try:
        STATE.parent.mkdir(parents=True, exist_ok=True)
        recent = [path] + [p for p in history() if p != path]
        with tempfile.NamedTemporaryFile(dir=STATE.parent, delete=False) as f:
            tmp = Path(f.name)
            f.write(b"\0".join(recent[:10]) + b"\0")
        tmp.replace(STATE)
    except OSError:
        if tmp:
            with suppress(OSError):
                tmp.unlink(missing_ok=True)


def paths():
    # The hidden first field preserves even tabs, newlines and non-UTF8 names.
    # Only printable labels are shown or searched. Never interpolate a path
    # into the shell command fzf runs for a preview.
    available = dict.fromkeys(p for p in sys.stdin.buffer.read().split(b"\0") if p)
    recent = history() if os.getenv("YORU_PROJECT_HISTORY") != "0" else []
    for p in dict.fromkeys(recent + list(available)):
        if p not in available:
            continue
        d = Path(os.fsdecode(p))
        parent = d.parent
        if parent.is_relative_to(HOME):
            parent = Path("~") / parent.relative_to(HOME)
        prefix = ink("  󰥔  ", MINT) if p in recent else ink("  󰉋  ", PURPLE)
        name = clean(d.name)
        yield (
            p.hex()
            + "\t"
            + prefix
            + (fit(name, 22) if len(name) < 22 else name)
            + " "
            + ink(clean(str(parent)), DIM)
        )


def preview(path):
    width = max(14, int(os.environ.get("FZF_PREVIEW_COLUMNS", "48")) - 5)

    def line(text, fg=WHITE):
        print("  " + ink(fit(clean(text), width).rstrip(), fg))

    def git(*args):
        try:
            r = subprocess.run(
                ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
                check=False,
                stdout=subprocess.PIPE,
                stdin=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=1,
                cwd=path,
            )
            if r.returncode == 0:
                return r.stdout
        except (OSError, subprocess.TimeoutExpired):
            pass
        return None

    try:
        entries = sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except OSError:
        line("Directory unavailable", RED)
        return
    files = {p.name for p in entries}
    language = next(
        (
            name
            for file, name in [
                ("pyproject.toml", "Python"),
                ("requirements.txt", "Python"),
                ("Cargo.toml", "Rust"),
                ("go.mod", "Go"),
                ("tsconfig.json", "TypeScript"),
                ("package.json", "Node.js"),
                ("CMakeLists.txt", "C++"),
                ("install.sh", "Shell"),
            ]
            if file in files
        ),
        "Git",
    )
    line("󰉋  " + path.name + "   ·   " + language, MINT)
    line("─" * width, "645e80")
    result = git("status", "--porcelain=v1", "-bz", "--untracked-files=normal")
    if result is not None:
        records = iter(result.split(b"\x00"))
        branch = os.fsdecode(next(records)[3:]).split("...")[0]
        counts = [0, 0, 0, 0]
        for item in records:
            if not item:
                continue
            if item[:2] in (b"DD", b"AU", b"UD", b"UA", b"DU", b"AA", b"UU"):
                counts[3] += 1
            elif item[:2] == b"??":
                counts[2] += 1
            else:
                counts[0] += int(item[:1] != b" ")
                counts[1] += int(item[1:2] != b" ")
                if b"R" in item[:2] or b"C" in item[:2]:
                    next(records, None)
        line("󰘬  " + branch, PURPLE)
        line(
            "  ".join(
                f"{n} {label}"
                for n, label in zip(counts, ["staged", "modified", "new", "conflicted"])
                if n
            )
            or "✓  Clean working tree",
            RED if counts[3] else GOLD if any(counts) else MINT,
        )
    else:
        line("Git status unavailable", DIM)
    last = git("log", "-1", "--no-show-signature", "--format=%h%x00%ar%x00%s")
    if last and last.count(b"\0") == 2:
        key, when, subject = os.fsdecode(last).strip().split("\0", 2)
        print()
        line("LAST COMMIT", BLUE)
        line(key + "   " + when, DIM)
        line(subject)
    print()
    line("FILES", BLUE)
    visible = [item for item in entries if not item.name.startswith(".")]
    for item in visible[:40]:
        isdir = item.is_dir()
        line(
            ("󰉋  " if isdir else "  ") + item.name + ("/" if isdir else ""),
            PURPLE if isdir else WHITE,
        )
    if len(visible) > 40:
        line(f"… {len(visible) - 40} more", DIM)


def pick():
    lines = list(paths())
    if not lines:
        print("No Git projects found. Check KITTY_PROJECT_ROOTS.", file=sys.stderr)
        return
    opts = [
        "fzf",
        "--no-multi",
        "--ansi",
        "--delimiter=\t",
        "--with-nth=2..",
        "--layout=reverse",
        "--height=90%",
        "--min-height=16",
        "--margin=0",
        "--padding=0,1",
        "--border=rounded",
        "--border-label=  Y O R U   /   PROJECTS  ",
        "--border-label-pos=3",
        "--prompt=     Find  ›  ",
        "--pointer=❯",
        "--gutter= ",
        "--info=inline-right",
        "--separator=─",
        "--header=  󰥔  Recent     󰉋  Projects",
        "--footer=  ↑↓ Move  Enter Open  Ctrl+/ Info  Esc Quit",
        "--bind=ctrl-/:toggle-preview",
        '--preview=python3 -I "$YORU_PREVIEW" preview {1}',
        "--preview-window=right:52%:border-left:noinfo:<44(down:55%:border-top:noinfo)",
        # Inherit Kitty's background everywhere, including the selected row.
        # Emphasize it with the cursor and text so opacity changes work live.
        (
            "--color=bg:-1,bg+:-1,preview-bg:-1,gutter:-1,"
            "fg:#e0def4,fg+:#62f3ce:bold,prompt:#62f3ce,pointer:#62f3ce,"
            "info:#acaac4,border:#908caa,label:#62f3ce,header:#c4a7e7,"
            "footer:#9ccfd8,separator:#645e80,hl:#f6c177,hl+:#f6c177"
        ),
    ]
    proc = subprocess.run(
        opts,
        input=("\n".join(lines) + "\n").encode(),
        check=False,
        stdout=subprocess.PIPE,
        env={**os.environ, "YORU_PREVIEW": str(Path(__file__).resolve())},
    )
    if proc.returncode == 2:
        # Older fzf builds lack the layout flags. Keep the NUL-safe picker.
        proc = subprocess.run(
            ["fzf", "--read0", "--print0", "--no-multi", "--prompt=Project > "],
            input=b"".join(
                bytes.fromhex(row.split("\t", 1)[0]) + b"\0" for row in lines
            ),
            check=False,
            stdout=subprocess.PIPE,
        )
        if proc.returncode == 0:
            sys.stdout.buffer.write(proc.stdout)
        return
    if proc.returncode == 0 and proc.stdout:
        sys.stdout.buffer.write(
            bytes.fromhex(proc.stdout.split(b"\t", 1)[0].decode()) + b"\0"
        )


if __name__ == "__main__":
    if sys.argv[1] == "preview":
        preview(Path(os.fsdecode(bytes.fromhex(sys.argv[2]))))
    elif sys.argv[1] == "pick":
        pick()
    elif sys.argv[1] == "remember":
        remember(sys.argv[2])
