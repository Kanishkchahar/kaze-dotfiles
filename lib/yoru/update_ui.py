"""Terminal views for Yoru. The Bash updater owns stdin and package prompts."""

import errno
import os
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import termios
import time
import unicodedata
from collections import Counter, deque
from contextlib import ExitStack
from functools import lru_cache
from pathlib import Path

RESET = "\033[0m"
BG, PANEL, LINE = "121212", "171f2e", "303e54"
INK, MUTED, DIM = "eff4ff", "a6b7d1", "788da9"
MINT, BLUE, VIOLET, GOLD, RED = "62f3ce", "79cfff", "b49aff", "ffc179", "ff819f"
LEVELS = {
    "INFO": BLUE,
    "OK": MINT,
    "SKIP": MUTED,
    "WARN": GOLD,
    "ERROR": RED,
    "STEP": VIOLET,
    "PKG": BLUE,
    "RAW": DIM,
}
ANSI = re.compile(r"(?:\x1b|\\033)\[[0-?]*[ -/]*[@-~]")
EVENT = re.compile(r"^\[(\d\d:\d\d:\d\d)\] ([A-Z ]+):? ?(.*)$")


def clean(s):
    # Never replay escape sequences from package output or old log files.
    return "".join(c for c in ANSI.sub("", s.expandtabs(4)) if c.isprintable())


def cells(s):
    return sum(
        0
        if unicodedata.combining(c)
        else 2
        if unicodedata.east_asian_width(c) in "WF"
        else 1
        for c in s
    )


def chunks(s, limit):
    start = width = 0
    for i, c in enumerate(s):
        n = cells(c)
        if width + n > limit:
            yield s[start:i]
            width, start = 0, i
        width += n
    yield s[start:]


def fit(s, width):
    if cells(s) > width:
        s = next(chunks(s, width - 1)) + "…"
    return s + " " * (width - cells(s))


@lru_cache(maxsize=256)
def color(rgb, bg=False):
    r, g, b = bytes.fromhex(rgb)
    return f"\033[{48 if bg else 38};2;{r};{g};{b}m"


def paint(text, fg=INK, bg=BG):
    return color(fg) + ("\033[49m" if bg == BG else color(bg, True)) + text


def row(w, *parts, bg=BG):
    """Join styled cells and fill the remainder of the terminal row."""
    line = "".join(parts)
    return line + paint(" " * max(0, w - cells(ANSI.sub("", line))), INK, bg)


def header(w, title, status="", shade=MINT):
    cap = " " + status + " " if status else ""
    label = "  " + title
    width = w - 13 - len(cap)
    return (
        paint("  Y O R U  ", BG, MINT)
        + paint("▓▒", MINT, PANEL)
        + paint(fit(label, width), INK, PANEL)
        + paint(cap, BG, shade)
    )


def footer(w, keys):
    parts = []
    used = 1
    for key, label in keys:
        n = cells(key + label) + 4
        if used + n > w:
            continue
        parts.extend(
            [paint(" " + key + " ", MINT, PANEL), paint(label + "  ", MUTED, PANEL)]
        )
        used += n
    return row(w, paint(" ", INK, PANEL), *parts, bg=PANEL)


def rule(w):
    return paint("─" * w, LINE)


def blend(a, b, t):
    return bytes(
        round(x + (y - x) * t) for x, y in zip(bytes.fromhex(a), bytes.fromhex(b))
    ).hex()


def progress(width, pct):
    n = width * pct // 100
    return (
        "".join(paint("━", blend(MINT, VIOLET, i / width)) for i in range(n))
        + paint("─" * (width - n), LINE)
        + paint(f" {pct:3d}%", MINT)
    )


def cpu_ticks(path="/proc/stat"):
    """Aggregate across cores. Guest time is already counted in user/nice."""
    try:
        with open(path, encoding="ascii") as source:
            fields = source.readline().split()
        if len(fields) < 6 or fields[0] != "cpu":
            return None
        ticks = list(map(int, fields[1:9]))
        return sum(ticks), ticks[3] + ticks[4]
    except (OSError, ValueError):
        return None


def cpu_usage(previous, current):
    if previous is None or current is None:
        return None
    total, idle = current[0] - previous[0], current[1] - previous[1]
    if total > 0 and 0 <= idle <= total:
        return round(100 * (total - idle) / total)
    return None


def memory_usage(path="/proc/meminfo"):
    try:
        with open(path, encoding="ascii") as source:
            values = {
                key: int(rest.split()[0])
                for line in source
                for key, _, rest in [line.partition(":")]
                if key in ("MemTotal", "MemAvailable")
            }
        total, available = values["MemTotal"], values["MemAvailable"]
        if total > 0 and 0 <= available <= total:
            return round(100 * (total - available) / total)
    except (OSError, KeyError, ValueError, IndexError):
        pass
    return None


def root_usage():
    try:
        _, used, free = shutil.disk_usage("/")
        return round(100 * used / max(1, used + free)), free
    except OSError:
        return None, None


def gauge(width, label, value, shade):
    size = width - len(label) - 10
    fill = round(size * (value or 0) / 100)
    text = f"{value:3}%" if value is not None else "   —"
    return (
        paint("  " + label + "  ", MUTED, PANEL)
        + paint("━" * fill, shade, PANEL)
        + paint("─" * (size - fill), LINE, PANEL)
        + paint(" " + text + " ", shade, PANEL)
    )


def received(path="/proc/net/dev"):
    """Bytes received across non-loopback interfaces, independent of the updater."""
    try:
        with open(path, encoding="ascii") as f:
            counters = [
                int(values.split()[0])
                for line in f
                if ":" in line
                for name, values in [line.rsplit(":", 1)]
                if name.strip() != "lo"
            ]
        return sum(counters) if counters else None
    except (OSError, ValueError, IndexError):
        return None


def speed(rate):
    if rate is None:
        return "unavailable"
    if rate >= 1024**2:
        return f"{rate / 1024**2:.1f} MiB/s"
    return f"{rate / 1024:.1f} KiB/s"


def graph(samples, width, height):
    """Stack eighth-block glyphs. Scale to the peak in the visible history."""
    values = list(samples)[-width:]
    peak = max([1024, *values])
    levels = [round(rate * height * 8 / peak) for rate in values]
    for y in reversed(range(height)):
        shade = blend("7259cc", BLUE, (y + 1) / height)
        line = "".join(" ▁▂▃▄▅▆▇█"[max(0, min(8, level - y * 8))] for level in levels)
        yield paint(line.rjust(width), shade, PANEL)


class History:
    """Browse the same saved runs in event, diagnostic and full-output views."""

    def __init__(self, directory):
        self.files = []
        self.index = 0
        try:
            self.files = sorted(
                (
                    p
                    for p in Path(directory).glob("update-*.log")
                    if not p.is_symlink() and p.is_file()
                ),
                key=lambda p: p.stat().st_mtime_ns,
                reverse=True,
            )
        except OSError:
            pass
        self.view = "Events"
        self.search = ""
        self.load()

    def load(self):
        self.cached = None
        self.last_step = None
        self.offset = 0
        self.entries = []
        self.counts = Counter()
        if not self.files:
            self.filename = "No maintenance logs yet"
            return
        file = self.files[self.index]
        self.filename = clean(file.name)
        try:
            with file.open(errors="replace", encoding="utf8") as stream:
                for raw in stream:
                    line = clean(raw.rstrip())
                    if not line:
                        continue
                    stamp, level, text = "", "RAW", line
                    match = EVENT.match(line)
                    if match:
                        stamp, kind, text = match.groups()
                        level = {
                            "SECTION": "STEP",
                            "PACKAGE": "PKG",
                            "FAILED UNIT": "ERROR",
                            "REBOOT RECOMMENDED": "WARN",
                            "FIRMWARE QUERY": "WARN",
                            "ARCH NEWS": "INFO",
                        }.get(kind, kind)
                        if kind == "RESULT":
                            # The detailed events already describe the outcome.
                            # Keep a result on the step row instead of repeating it.
                            _, sep, result = text.partition(" · ")
                            if sep and self.last_step is not None:
                                index = self.last_step
                                when, code, heading, source = self.entries[index]
                                self.entries[index] = (
                                    when,
                                    code,
                                    heading.rstrip(".") + "   /   " + result,
                                    source,
                                )
                                self.last_step = None
                                level = "RAW"
                            else:
                                level = "SKIP" if " · skip · " in text else "INFO"
                        if level == "STEP":
                            self.last_step = len(self.entries)
                        if level not in LEVELS:
                            level, text = "INFO", line[11:]
                        if kind == "FAILED UNIT":
                            text = "Failed unit · " + text
                        if kind == "REBOOT RECOMMENDED":
                            text = "Reboot recommended · " + text
                    self.counts[level] += 1
                    self.entries.append((stamp, level, text, line))
        except OSError:
            self.counts["ERROR"] = 1
            self.entries = [
                ("", "ERROR", "Could not read this run.", "Could not read this run.")
            ]

    def key(self, key):
        if key in ("[", "]") and self.files:
            self.index = (self.index + (1 if key == "[" else -1)) % len(self.files)
            self.load()
        elif key in ("w", "r"):
            view = "Issues" if key == "w" else "Raw"
            self.view = "Events" if self.view == view else view
            self.offset = 0
        elif key == "clear":
            self.search = ""
            self.offset = 0
        elif key.startswith("find "):
            self.search = clean(key[5:])
            self.offset = 0
        elif key == "g":
            self.offset = 0
        elif key == "G":
            self.offset = self.end
        else:
            delta = {"j": 1, "k": -1, "next": self.page, "prev": -self.page}
            self.offset = max(0, min(self.end, self.offset + delta.get(key, 0)))

    def filtered(self, w):
        content = []
        for stamp, level, text, raw in self.entries:
            if self.view == "Issues" and level not in ("WARN", "ERROR"):
                continue
            if self.view == "Events" and level == "RAW":
                continue
            if self.search.casefold() not in raw.casefold():
                continue
            if self.view == "Raw":
                content.extend(
                    paint("  " + s, MUTED if level == "RAW" else LEVELS[level])
                    for s in chunks(raw, w - 4)
                )
                continue
            shade = LEVELS[level]
            bg = PANEL if level == "STEP" else BG
            for i, line in enumerate(chunks(text, w - 24)):
                lead = (
                    (
                        paint("  " + stamp.ljust(8) + "  ", DIM, bg)
                        + paint(" " + level.ljust(5) + " ", BG, shade)
                        + paint("  ", INK, bg)
                    )
                    if not i
                    else paint(" " * 21, INK, bg)
                )
                content.append(
                    row(
                        w,
                        lead,
                        paint(
                            line,
                            shade if level in ("WARN", "ERROR", "STEP") else INK,
                            bg,
                        ),
                        bg=bg,
                    )
                )
        return content

    def lines(self, w, height):
        self.page = max(1, height - 8)
        # Scrolling should cost a page, regardless of how long the log is.
        key = (self.view, self.search, w)
        if key != self.cached:
            self.content = self.filtered(w)
            self.cached = key
        content = self.content
        self.end = max(0, len(content) - self.page)
        self.offset = min(self.offset, self.end)
        count = f"{self.index + 1}/{len(self.files)}" if self.files else "0/0"
        rows = [
            header(w, "Run history   /   " + self.view, count, VIOLET),
            row(w, paint("  " + fit(self.filename, w - 4), MUTED)),
            row(
                w,
                paint("  ✓ " + str(self.counts["OK"]) + " passed    ", MINT),
                paint("! " + plural(self.counts["WARN"], "warning") + "    ", GOLD),
                paint("× " + plural(self.counts["ERROR"], "error"), RED),
            ),
            rule(w),
        ]
        visible = content[self.offset : self.offset + self.page]
        if not visible:
            empty = (
                "No matching entries"
                if self.search
                else "No warnings or errors"
                if self.view == "Issues"
                else "No events recorded. Press r for raw output."
            )
            visible = [row(w, paint("  " + empty, MUTED))]
        rows.extend(row(w, x) for x in visible)
        rows.extend([row(w)] * (self.page - len(visible)))
        pos = f"{self.offset + 1 if content else 0}–{min(self.offset + self.page, len(content))} / {len(content)}"
        hint = "  / " + self.search if self.search else "  ↑↓ Scroll   PgUp PgDn   g G"
        rows.append(row(w, paint(fit(hint, w - len(pos) - 2), BLUE), paint(pos, MUTED)))
        rows.append(
            footer(
                w,
                [
                    ("q", "Back"),
                    ("[]", "Runs"),
                    ("w", "Issues"),
                    ("r", "Raw"),
                    ("/", "Find"),
                    ("c", "Clear"),
                ],
            )
        )
        return rows


def plural(n, label):
    return f"{n} {label}" + ("" if n == 1 else "s")


def pending_lines(work, counts, w):
    """Render a standalone check without reading a failed query's partial output."""
    sources = (("Arch", BLUE), ("AUR", "c4a7e7"), ("Flatpak", MINT))
    checked = sum(n.isdecimal() for n in counts)
    total = sum(int(n) for n in counts if n.isdecimal())
    failed = "unknown" in counts
    status = f"{total} available" if not failed else f"{total} confirmed"
    if w >= 32 + len(status):
        yield header(w, "Pending updates", status, GOLD if failed else "9ccfd8")
    else:
        yield paint("Pending updates", MINT)
        yield paint(status, GOLD if failed else INK)

    summary = ""
    for (source, shade), count in zip(sources, counts):
        label = f"● {source}  {count}"
        if cells(ANSI.sub("", summary)) + len(label) + 4 > w and summary:
            yield summary
            summary = ""
        tone = GOLD if count == "unknown" else DIM if count == "unavailable" else shade
        summary += paint(("    " if summary else "  ") + label, tone)
    yield summary
    yield rule(w)
    if total:
        wide = w >= 70
        # Reserve space for the source, an arrow and margins. Let package
        # names and both version numbers grow with the window.
        ver = (w - 16) // 4
        name = w - 16 - 2 * ver
        if wide:
            yield paint(
                f"  {'Source':10}{'Package':{name}}{'Installed':{ver}}   Available",
                MUTED,
            )
        for (source, shade), count in zip(sources, counts):
            if not count.isdecimal() or not int(count):
                continue
            if not wide:
                yield paint("  " + source, shade)
            for raw in (work / source).read_text(errors="replace").splitlines():
                line = clean(raw).strip()
                if not line:
                    continue
                match = re.fullmatch(r"(\S+)\s+(\S+)\s+->\s+(.+)", line)
                pkg, old, new = match.groups() if match else (line, "—", "Update ready")
                if (
                    wide
                    and cells(pkg) < name
                    and cells(old) <= ver
                    and cells(new) <= ver
                ):
                    yield (
                        paint(f"  {source:10}", shade)
                        + paint(fit(pkg, name))
                        + paint(fit(old, ver), MUTED)
                        + paint(" → " if match else "   ", DIM)
                        + paint(new, MINT)
                    )
                else:
                    # Preserve long identifiers and versions for copying.
                    if wide:
                        yield paint("  " + source, shade)
                    for part in chunks(pkg, w - 4):
                        yield paint("    " + part)
                    versions = f"{old} → {new}" if match else new
                    for part in chunks(versions, w - 6):
                        yield paint("      " + part, MINT)
        yield rule(w)
    elif not failed:
        yield paint("  No pending updates", MINT)

    note = plural(checked, "source") + " checked"
    if failed:
        yield paint("  Incomplete results", GOLD)
    if total and w >= 40:
        hint = (
            paint("  Run ", MUTED)
            + paint("update", MINT)
            + paint(" to review and install", MUTED)
        )
        gap = w - cells(ANSI.sub("", hint)) - len(note) - 2
        if gap >= 2:
            yield hint + paint(" " * gap + note, MUTED)
            return
        yield hint
    yield paint("  " + note, MUTED)


def package_lines(text, w):
    yield header(w, "Pending updates", "READ ONLY", BLUE)
    for raw in text.splitlines():
        line = clean(raw).strip()
        if not line:
            continue
        if line in ("Arch updates", "AUR updates", "Flatpak updates"):
            yield rule(w)
            yield row(w, paint("  " + line, VIOLET))
        elif " -> " in line:
            before, after = line.split(" -> ", 1)
            pkg, _, version = before.partition(" ")
            columns = w - 12 - cells(pkg + version + after)
            if columns >= 0:
                yield row(
                    w,
                    paint("  " + pkg + " " * (columns + 3)),
                    paint(version, MUTED),
                    paint("  →  ", DIM),
                    paint(after, MINT),
                )
            else:
                yield from (paint("  " + part) for part in chunks(line, w - 4))
        else:
            for part in chunks(line, w - 4):
                yield row(w, paint("  " + part, GOLD if "unknown" in line else INK))
    yield rule(w)


# Never change the width of a native progress bar,
# delay a prompt until a newline, or capture an answer for the log.
ACTIVITY = re.compile(
    rb"(?P<fetch>\b(?:downloading|retrieving packages)\b|\b[KMGT]?i?B/s\b)"
    rb"|(?P<install>\b(?:upgrading|installing|reinstalling|updating)\b)"
    rb"|(?P<remove>\b(?:removing|uninstalling)\b)",
    re.IGNORECASE,
)


DOWNLOAD = re.compile(
    rb"(?P<rate>[0-9.,]{1,16} +[KMGT]?i?B/s) +"
    rb"(?P<clock>(?:[0-9]+:)?[0-9]{2}:[0-9]{2}|--:--) +"
    rb"\[[# -]+\] +(?P<pct>[0-9]{1,3})%"
)


def download_bar(match, animate):
    # Pacman changes the clock from time remaining to elapsed at completion.
    pct = int(match["pct"])
    clock = match["clock"].decode()
    rate = match["rate"].decode()
    timing = (" in " if pct == 100 else "ETA ") + clock
    width = len(match[0]) - len(rate + timing) - 9
    if pct > 100 or width < 4:
        return match[0]
    filled = width * pct // 100
    tip = "╸"
    if animate and 0 < pct < 100:
        tip = "╸╺━╸"[int(time.monotonic() * 8) % 4]
    remaining = width - filled
    track = color(MINT if pct == 100 else BLUE) + "━" * filled
    if remaining and pct:
        track += color(MINT) + tip
        remaining -= 1
    track += color(LINE) + "─" * remaining
    return (
        color(BLUE)
        + rate
        + "  "
        + color(MUTED)
        + timing
        + "  "
        + track
        + color(MINT)
        + f" {pct:3d}%"
        + color(BLUE)
    ).encode()


def tint_activity(data, animate=True):
    def tint(match):
        line = match[0]
        action = ACTIVITY.search(line)
        if (
            not action
            or b"\x1b]" in line
            or b"?" in line.replace(b"\x1b[?25l", b"").replace(b"\x1b[?25h", b"")
        ):
            return line
        if action.lastgroup == "fetch" and b"%" in line:
            line = DOWNLOAD.sub(lambda m: download_bar(m, animate), line)
        shade = {"fetch": BLUE, "install": MINT, "remove": GOLD}[action.lastgroup]
        return color(shade).encode() + line + b"\033[39m"

    return re.sub(rb"[^\r\n]+", tint, data)


def package_stream(command, animate):
    # Only stdout uses a pseudo-terminal. The program inherits the controlling
    # terminal, stdin, stderr and foreground process group (including Ctrl+C).
    try:
        master, slave = os.openpty()
        settings = termios.tcgetattr(slave)
        settings[1] &= ~termios.OPOST
        termios.tcsetattr(slave, termios.TCSANOW, settings)

        def resize(*_):
            termios.tcsetwinsize(master, termios.tcgetwinsize(1))

        resize()
    except (OSError, termios.error, AttributeError):
        os.execvp(command[0], command)
    signal.signal(signal.SIGWINCH, resize)
    try:
        proc = subprocess.Popen(command, stdout=slave)
    except OSError as exc:
        print(exc, file=sys.stderr)
        return 127
    os.close(slave)
    # The child handles interrupts itself. Always wait for the transaction.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    # Join fragments of a progress line when a PTY read splits the bar.
    # Only incomplete rates can wait, for at most one short interval.
    partial = b""
    try:
        while True:
            if partial and not select.select([master], [], [], 0.012)[0]:
                sys.stdout.buffer.write(tint_activity(partial, animate))
                sys.stdout.buffer.flush()
                partial = b""
            if not select.select([master], [], [], 0.25)[0]:
                if proc.poll() is not None:
                    break
                continue
            try:
                chunk = os.read(master, 8192)
            except OSError as exc:
                if exc.errno != errno.EIO:
                    raise
                break
            if not chunk:
                break
            if partial:
                chunk = partial + chunk
                partial = b""
            else:
                tail = chunk[max(chunk.rfind(b"\r"), chunk.rfind(b"\n")) + 1 :]
                if b"B/s" in tail and b"%" not in tail and b"?" not in tail:
                    partial = tail
                    chunk = chunk[: -len(tail)]
            sys.stdout.buffer.write(tint_activity(chunk, animate))
            sys.stdout.buffer.flush()
    finally:
        signal.signal(signal.SIGWINCH, signal.SIG_DFL)
        os.close(master)
        status = proc.wait()
        if partial:
            sys.stdout.buffer.write(tint_activity(partial, animate))
    return status if status >= 0 else 128 - status


class LaunchChecks:
    """Run read-only queries while the menu is open, without owning its tty."""

    def __init__(self):
        self.jobs = {}
        self.files = ExitStack()
        self.pending = ["…"] * 3
        self.failed = ["…"] * 2
        self.used = None

    def start(self, checker):
        self.close()
        self.pending = ["…"] * 3
        self.failed = ["…"] * 2
        self.deadline = time.monotonic() + 25
        flags = ["--failed", "--no-legend", "--plain", "--no-pager"]
        for i, cmd in enumerate(
            [
                ["systemctl", *flags],
                ["systemctl", "--user", *flags],
                [checker, "--counts"],
            ]
        ):
            try:
                # A full pipe must never block a check with many failed units.
                output = self.files.enter_context(tempfile.TemporaryFile())  # noqa: SIM115
                proc = subprocess.Popen(
                    cmd,
                    stdin=subprocess.DEVNULL,
                    stdout=output,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                self.jobs[i] = (proc, output)
            except OSError:
                self.set_result(i, None, b"")

    def set_result(self, index, status, data):
        fields = data.decode(errors="replace").split()
        if index == 2:
            if status not in (0, 1) or len(fields) != 3:
                fields = ["?"] * 3
            self.pending = [
                v
                if re.fullmatch("[0-9]{1,6}", v)
                else "–"
                if v == "unavailable"
                else "?"
                for v in fields
            ]
        else:
            self.failed[index] = str(len(data.splitlines())) if status == 0 else "?"

    def poll(self):
        if self.jobs and time.monotonic() >= self.deadline:
            self.close()
        for index, (proc, output) in list(self.jobs.items()):
            if proc.poll() is not None:
                with output:
                    output.seek(0)
                    self.set_result(index, proc.returncode, output.read())
                del self.jobs[index]

    def close(self):
        for index, (proc, output) in self.jobs.items():
            if proc.poll() is None:
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                    proc.wait(timeout=0.25)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()
            self.set_result(index, None, b"")
        self.jobs.clear()
        self.files.close()

    def storage(self):
        self.used, free = root_usage()
        return f"{free / 1024**3:.1f} GiB free" if free is not None else "unavailable"

    def lines(self, w):
        parts = [paint("  PENDING    ", BLUE)]
        for name, value in zip(("Arch", "AUR", "Flatpak"), self.pending):
            shade = GOLD if value == "?" else MINT if value.isdigit() else DIM
            parts.extend([paint(name + " ", MUTED), paint(fit(value, 7), shade)])
        yield row(w, *parts)
        parts = [paint("  HEALTH     ", VIOLET)]
        for name, value in zip(("System", "User"), self.failed):
            shade = MINT if value == "0" else DIM if value == "…" else GOLD
            parts.extend([paint(name + " ", MUTED), paint(fit(value, 7), shade)])
        yield row(w, *parts, paint("failed units", DIM))
        free = self.storage()
        meter = progress(min(40, w - 44), self.used) if self.used is not None else ""
        yield row(
            w,
            paint("  ROOT /     ", MINT),
            paint(fit(free, 19)),
            meter,
            paint(" used", MUTED) if meter else "",
        )


class Dashboard:
    def __init__(self, animate, dry):
        self.animate, self.dry = animate, dry
        self.mode = "idle"
        self.checks = LaunchChecks()
        self.rows = []
        self.height = 0
        self.size = None
        self.samples = deque(maxlen=110)
        self.last_rx = self.rate = None
        self.started = self.sampled = time.monotonic()
        self.cpu = self.memory = self.disk = self.ticks = None
        self.peaks = {}

    def sample(self):
        now = time.monotonic()
        if (
            self.ticks is not None or self.last_rx is not None
        ) and 0 <= now - self.sampled < 0.45:
            return
        rx = received()
        if (
            rx is not None
            and self.last_rx is not None
            and rx >= self.last_rx
            and now > self.sampled
        ):
            self.rate = (rx - self.last_rx) / (now - self.sampled)
            self.samples.append(self.rate)
        else:
            self.rate = None
            self.samples.clear()
        self.last_rx, self.sampled = rx, now
        ticks = cpu_ticks()
        self.cpu, self.ticks = cpu_usage(self.ticks, ticks), ticks
        self.memory = memory_usage()
        self.disk, _ = root_usage()
        for key, value in (("CPU", self.cpu), ("RAM", self.memory), ("RX", self.rate)):
            if value is not None:
                self.peaks[key] = max(value, self.peaks.get(key, 0))

    def event(self, name, args):
        if name == "header":
            self.helper = clean(args[0])[:14]
            self.meta = self.helper + "  ·  " + clean(args[1])[:9] + " free"
            self.last = clean(args[2])[:16]
            self.mode = "header"
        elif name in ("menu", "select"):
            self.mode = name
            self.choice = int(args[0])
            entries = args[1:]
            count = len(entries) // 2 if name == "menu" else len(entries)
            self.items = entries[:count]
            self.descriptions = entries[count:]
        elif name == "plan":
            self.mode = "idle"
            self.plan = args
            self.results = {}
            self.current = -1
            self.started = time.monotonic()
            self.samples.clear()
            self.last_rx = self.rate = self.ticks = None
            self.peaks.clear()
        elif name == "step":
            self.mode = "run"
            self.current = int(args[0]) - 1
        elif name == "result":
            self.results[self.current] = args
        elif name == "summary":
            self.sample()
            self.mode = "summary"
            self.runtime, self.arch, self.flatpak, self.space, self.reboot = args[:5]
            end = 6 + int(args[5])
            self.changes, args = args[6:end], args[end:]
            self.summary = [args[i : i + 3] for i in range(0, len(args), 3)]
        elif name == "release":
            self.mode = "idle"

        elif name == "logs":
            self.mode = "logs"
            self.history = History(sys.argv[3])
        elif name == "key":
            self.history.key(args[0])

    def banner(self, w, section):
        label = "DRY RUN" if self.dry else "ARCH LINUX"
        return [
            header(w, section, label, GOLD if self.dry else MINT),
            row(
                w,
                paint(
                    "  "
                    + fit(
                        self.helper
                        if self.mode == "menu" and not self.dry
                        else self.meta,
                        w - 36,
                    ),
                    BLUE,
                ),
                paint("Last upgrade  " + self.last, MUTED),
            ),
        ]

    def menu(self, w, height):
        main = self.mode == "menu"
        n = sum(item[0] == "1" for item in self.items)
        title = (
            "System maintenance"
            if main
            else f"Select components   {n}/{len(self.items)}"
        )
        rows = self.banner(w, title)
        if main and not self.dry:
            rows.extend(self.checks.lines(w))
        rows.append(rule(w))
        roomy = height >= 25
        names = ["Packages", "Maintenance", "Session"]
        shades = [MINT, BLUE, VIOLET]
        for i, item in enumerate(self.items):
            group = 0 if i < 3 else 1 if i < 5 else 2
            if main and i in (0, 3, 5):
                rows.append(row(w, paint("  " + names[group].upper(), shades[group])))
            elif not main and not i:
                rows.append(row(w, paint("  COMPONENTS", MINT)))
            elif roomy and not main:
                rows.append(row(w))
            on = i == self.choice
            shade = shades[group] if main else MINT
            fill = (
                "183736"
                if on and shade == MINT
                else "1a2d42"
                if on and shade == BLUE
                else "2c2546"
                if on
                else BG
            )
            mark = item[0] if main else "✓" if item[0] == "1" else "·"
            parts = [
                paint("▌ " if on else "  ", shade, fill),
                paint(" " + mark + " ", BG if on else shade, shade if on else PANEL),
                paint(
                    "  " + fit(item[1:], 20 if main else w - 11),
                    INK if not on else shade,
                    fill,
                ),
            ]
            if main and w >= 69:
                parts.append(
                    paint(fit(self.descriptions[i], w - 31), INK if on else MUTED, fill)
                )
            parts.append(paint(" › " if on else "   ", shade, fill))
            rows.append(row(w, *parts, bg=fill))
            if roomy and main and i in (2, 4):
                rows.append(row(w))
        rows.append(rule(w))
        if main and w < 69:
            rows.append(row(w, paint("  " + self.descriptions[self.choice], BLUE)))
        keys = (
            [("↑↓", "Move"), ("Enter", "Run"), ("1–6", "Select"), ("q", "Quit")]
            if main
            else [
                ("↑↓", "Move"),
                ("Space", "Toggle"),
                ("a", "All"),
                ("Enter", "Run"),
                ("q", "Cancel"),
            ]
        )
        if main and not self.dry:
            keys.append(("r", "Refresh"))
        rows.append(footer(w, keys))
        return rows

    @staticmethod
    def step_line(width, label, state, duration, final=False):
        mark, shade = {
            "ok": ("✓", MINT),
            "skip": ("–", DIM),
            "warn": ("!", GOLD),
            "fail": ("×", RED),
            "active": ("›", MINT),
            "wait": ("○", DIM),
        }[state]
        fill = {"active": "183736", "fail": "381f30", "warn": "32281f"}.get(state, BG)
        suffix = (state.upper() + "  " if final else "") + duration
        if state == "active":
            suffix = "RUNNING"
        return (
            paint("  " + mark + " ", shade, fill)
            + paint(
                fit(label, width - 6 - len(suffix)),
                INK if state in ("ok", "skip") else shade,
                fill,
            )
            + paint(suffix + "  ", shade if final or state == "active" else MUTED, fill)
        )

    def timeline(self, w, height):
        self.sample()
        done, count = len(self.results), len(self.plan)
        elapsed = int(time.monotonic() - self.started)
        third = w // 3
        rows = [
            header(
                w,
                ("DRY RUN" if self.dry else "UPDATE") + "   /   RUNNING",
                f"{elapsed // 60:02}:{elapsed % 60:02}",
                BLUE,
            ),
            row(
                w,
                paint(f"  {done}/{count} steps finished".ljust(24), MUTED),
                progress(w - 31, done * 100 // max(count, 1)),
            ),
            gauge(third, "CPU", self.cpu, BLUE)
            + gauge(third, "RAM", self.memory, VIOLET)
            + gauge(w - 2 * third, "DISK /", self.disk, MINT),
            rule(w),
        ]
        # Always leave ten lines for the foreground program and its prompts.
        space = max(3, min(count, height - 15))
        first = max(0, min(count - space, self.current - space // 2))
        split = min(48, max(32, w * 2 // 5))
        right = w - split - 5
        side = [
            paint("SYSTEM RX", BLUE) + paint(fit("   " + speed(self.rate), right - 9))
        ]
        if self.rate is not None:
            side.extend(graph(self.samples, right, space - 2))
        else:
            side.append(paint(fit("Sampling network…", right), MUTED, PANEL))
            side.extend([paint(" " * right, MUTED, PANEL)] * (space - 3))
        peak = speed(self.peaks["RX"]) if "RX" in self.peaks else "—"
        side.append(paint(fit("Peak  " + peak, right), MUTED))
        for i, chart in enumerate(side, first):
            line = paint(" " * split)
            if i < count:
                state, duration = self.results.get(
                    i, ("active" if i == self.current else "wait", "")
                )
                line = self.step_line(split, self.plan[i], state, duration)
            rows.append(line + paint(" │ ", LINE) + chart + paint("  "))
        rows.append(rule(w))
        return rows

    def completion(self, w, height):
        counts = Counter(state for _, state, _ in self.summary)
        title = "DRY RUN" if self.dry else "UPDATE"
        if counts["fail"] or counts["warn"]:
            failed = bool(counts["fail"])
            status, shade = ("ERRORS", RED) if failed else ("WARNINGS", GOLD)
            key = "fail" if failed else "warn"
            issues = [name for name, state, _ in self.summary if state == key]
            outcome = ("×  Failed   " if failed else "!  Review   ") + " · ".join(
                issues
            )
        else:
            status, shade = "COMPLETE", MINT
            outcome = "✓  Preview complete" if self.dry else "✓  Maintenance complete"
        finished = f"{len(self.results)}/{len(self.plan)} steps finished"
        rows = [
            header(w, title + "   /   SUMMARY   /   " + status, self.runtime, shade),
            row(
                w,
                paint("  " + fit(outcome, w - len(finished) - 5), shade, PANEL),
                paint(finished + "   ", INK, PANEL),
                bg=PANEL,
            ),
            row(
                w,
                paint(f"  ✓ {counts['ok']} passed   ", MINT),
                paint("! " + plural(counts["warn"], "warning") + "   ", GOLD),
                paint(f"× {counts['fail']} failed   ", RED),
                paint(f"– {counts['skip']} skipped", MUTED),
            ),
            rule(w),
        ]
        split = max(33, w // 2)
        right = w - split - 5

        def metric(name, text, accent=INK):
            return paint(name, MUTED) + paint(
                fit(text, right - len(name)).rstrip().rjust(right - len(name)), accent
            )

        def peak(name):
            return f"{self.peaks[name]}%" if name in self.peaks else "—"

        rx = speed(self.peaks["RX"]) if "RX" in self.peaks else "—"
        stats = [
            paint(fit("RUN STATISTICS", right), VIOLET),
            metric("Duration        ", self.runtime),
            metric("Reclaimed on / ", self.space, MINT),
            metric("Peak CPU        ", peak("CPU"), BLUE),
            metric("Peak RAM        ", peak("RAM"), VIOLET),
            metric("Peak RX  ", rx, BLUE),
        ]
        for i in range(max(len(self.summary), len(stats))):
            left = (
                self.step_line(split, *self.summary[i], final=True)
                if i < len(self.summary)
                else paint(" " * split)
            )
            value = stats[i] if i < len(stats) else ""
            rows.append(row(w, left, paint(" │ ", LINE), value))
        rows.append(rule(w))
        arch = paint("  Arch/AUR  ", MUTED, PANEL) + paint(self.arch, MINT, PANEL)
        flatpak = paint("  Flatpak  ", MUTED, PANEL) + paint(self.flatpak, BLUE, PANEL)
        if cells(ANSI.sub("", arch + flatpak)) > w:
            rows.append(row(w, arch, bg=PANEL))
            arch = ""
        rows.append(row(w, arch, flatpak, bg=PANEL))
        # Leave room for the reboot row, history hint and shell prompt.
        visible = max(0, height - len(rows) - 4)
        for change in self.changes[:visible]:
            name, _, version = clean(change).partition("  ")
            rows.append(
                row(
                    w,
                    paint("  " + fit(name, split - 2), BLUE),
                    paint(fit(version, w - split - 1), MINT),
                )
            )
        shade = GOLD if self.reboot.startswith(("recommended", "check")) else INK
        rows.append(
            row(
                w,
                paint("  Reboot    ", MUTED, PANEL),
                paint(self.reboot, shade, PANEL),
                bg=PANEL,
            )
        )
        return rows

    def lines(self, width, height):
        w = min(116, width - 2)
        if self.mode in ("menu", "select"):
            rows = self.menu(w, height)
        elif self.mode == "logs":
            rows = self.history.lines(w, height)
        elif self.mode == "header":
            rows = self.banner(w, "System maintenance")
        elif self.mode == "summary":
            rows = self.completion(w, height)
        else:
            rows = self.timeline(w, height)
        return [line + RESET for line in rows]

    # Reserve the top rows with DECSTBM while the native updater writes
    # below. Save/restore the foreground cursor and colors on every redraw.
    def release(self):
        if self.height:
            os.write(3, b"\0337\033[r\0338")
            self.height = 0
        self.rows = []

    def draw(self):
        if self.mode == "idle":
            self.release()
            return
        size = os.get_terminal_size(3)
        # A full redraw after reflow can erase a package manager's active prompt.
        # Give the foreground process the terminal until this run ends.
        if self.mode == "run" and self.height and size != self.size:
            self.release()
            self.mode = "small"
            return
        if self.mode == "small" or size.columns < 64 or size.lines < 20:
            self.release()
            self.mode = "small"
            return
        if size != self.size:
            self.release()
        self.size = size
        rows = self.lines(*size)
        if self.mode in ("summary", "header"):
            self.release()
            os.write(3, ("\n" + "\n".join(rows) + "\n").encode())
            self.mode = "idle"
            return
        start = not self.rows or len(rows) != len(self.rows)
        parts = ["\033[2J\033[H" if start else "\0337"]
        for y, line in enumerate(rows):
            if start or line != self.rows[y]:
                parts.append(f"\033[{y + 1};1H\033[K" + line)
        if start:
            top = len(rows) + 1
            if self.mode == "run":
                self.height = len(rows)
                parts.append(f"\033[{top};{size.lines}r")
            parts.append(f"\033[{top};1H")
        else:
            parts.append("\0338")
        if len(parts) > 2 or start:
            os.write(3, "".join(parts).encode())
        self.rows = rows


def main():
    if sys.argv[1] == "pending":
        width = min(shutil.get_terminal_size().columns - 1, 116)
        if width < 24:
            sys.exit(1)  # Let the caller print the plain report.
        for line in pending_lines(Path(sys.argv[2]), sys.argv[3:], width):
            print(line + RESET)
        return
    if sys.argv[1] == "stream":
        animate = os.environ.pop("YORU_STREAM_ANIMATE", "true") == "true"
        sys.exit(package_stream(sys.argv[2:], animate))
    if sys.argv[1] == "packages":
        width = os.get_terminal_size(1).columns
        text = sys.stdin.read()
        if width < 64:
            print(text, end="")
        else:
            for line in package_lines(text, min(width - 2, 116)):
                print(line + RESET)
        return
    ui = Dashboard(sys.argv[1] == "true", sys.argv[2] == "true")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        while True:
            moving = ui.animate and ui.mode == "run"
            timeout = 0.5 if moving else None
            if ui.mode == "menu" and not ui.dry:
                timeout = 0.2 if ui.checks.jobs else 5
            if not select.select([0], [], [], timeout)[0]:
                ui.checks.poll()
                ui.draw()
                continue
            line = sys.stdin.readline()
            if not line:
                break
            name, *args = line.rstrip("\n").split("\t")
            if ui.mode == "menu" and name == "release":
                ui.checks.close()
            if not ui.dry and (
                (name == "menu" and ui.mode != "menu") or name == "refresh"
            ):
                ui.checks.start(sys.argv[4])
            if ui.mode != "small":
                ui.event(name, args)
            ui.draw()
            print(ui.mode, flush=True)
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    finally:
        ui.checks.close()
        ui.release()


if __name__ == "__main__":
    main()
