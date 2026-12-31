"""File rows and read-only previews shared by Ctrl+T and Kitty's overlay."""

import os
import shutil
import signal
import stat
import subprocess
import sys
from pathlib import Path

MINT, BLUE, GOLD = "62f3ce", "79cfff", "f6c177"
IRIS, ICE, ROSE = "c4a7e7", "9ccfd8", "ebbcba"
TYPES = {
    ".py": ("", BLUE, "Python"),
    ".js": ("", GOLD, "JavaScript"),
    ".ts": ("", BLUE, "TypeScript"),
    ".lua": ("", BLUE, "Lua"),
    ".rs": ("", ROSE, "Rust"),
    ".go": ("", ICE, "Go"),
    ".html": ("", ROSE, "HTML"),
    ".css": ("", BLUE, "CSS"),
    ".md": ("", ICE, "Markdown"),
    ".json": ("", GOLD, "JSON"),
    ".toml": ("", ROSE, "TOML"),
    ".conf": ("", IRIS, "Config"),
    ".sh": ("", MINT, "Shell"),
    ".svg": ("", GOLD, "SVG"),
}


def ink(text, rgb):
    r, g, b = bytes.fromhex(rgb)
    return f"\033[38;2;{r};{g};{b}m{text}\033[0m"


def file_row(path):
    # The shell widgets consume one path per line. Never split control
    # characters into extra selections or let them style the terminal.
    if not path or not path.isprintable() or path[-1].isspace():
        return None
    if path.endswith("/"):
        icon, color = "", MINT
    else:
        icon, color, _ = TYPES.get(
            os.path.splitext(path)[1].lower(), ("", ICE, "File")
        )
    if path.startswith("-") or path[0].isspace():
        path = "./" + path
    return ink(icon, color) + "\t" + path


def list_files():
    fd = shutil.which("fd") or shutil.which("fdfind")
    cmd = (
        [fd, "--hidden", "--exclude", ".git", "--print0"]
        if fd
        else ["find", ".", "-name", ".git", "-prune", "-o", "-print0"]
    )
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        tail = b""
        while block := proc.stdout.read1(65536):
            *paths, tail = (tail + block).split(b"\0")
            for raw in paths:
                path = os.fsdecode(raw).removeprefix("./")
                if not fd and os.path.isdir(path):
                    path += "/"
                row = file_row(path)
                if row:
                    print(row)
            sys.stdout.flush()
        return proc.wait()


def preview(path):
    print(ink("  " + path.name, MINT), flush=True)
    if path.is_dir():
        print(ink("  Folder   ·   2 levels\n", ICE), flush=True)
        if shutil.which("eza"):
            os.execlp(
                "eza",
                "eza",
                "--tree",
                "--level=2",
                "--icons=always",
                "--color=always",
                "--",
                str(path),
            )
        os.execlp("ls", "ls", "-b", "--", str(path))
    if not path.is_file():
        print("  No regular file to preview")
        return
    # Bound reads even for large files and avoid blocking on special files.
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK), "rb") as f:
        info = os.fstat(f.fileno())
        if not stat.S_ISREG(info.st_mode):
            return
        data = f.read(1024 * 1024)
    size = info.st_size
    units = f"{size:,} B" if size < 1024 else f"{size / 1024:.1f} KiB"
    if b"\0" in data:
        print(ink(f"  Binary   ·   {units}", ICE))
        return
    kind = TYPES.get(path.suffix.lower(), ("", "", "Text"))[2]
    count = data.count(b"\n") + int(bool(data) and not data.endswith(b"\n"))
    lines = (
        f"{count} line" + ("" if count == 1 else "s")
        if size <= len(data)
        else "First 1 MiB"
    )
    print(ink(f"  {kind}   ·   {lines}   ·   {units}\n", ICE), flush=True)
    text = data.decode(errors="replace")
    text = "".join(c for c in text if c.isprintable() or c in "\n\t")
    if shutil.which("bat"):
        result = subprocess.run(
            [
                "bat",
                "--paging=never",
                "--color=always",
                "--decorations=always",
                "--style=numbers",
                "--line-range=:300",
                "--file-name",
                str(path),
                "-",
            ],
            check=False,
            input=text.encode(),
            stderr=subprocess.DEVNULL,
        )
        if result.returncode == 0:
            return
    print("\n".join(text.splitlines()[:300]))


if __name__ == "__main__":
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    if sys.argv[1] == "list":
        sys.exit(list_files())
    try:
        preview(Path(sys.argv[2]))
    except OSError as error:
        print("  Preview unavailable:", error.strerror)
