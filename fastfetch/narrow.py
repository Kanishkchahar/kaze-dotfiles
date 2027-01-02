"""Fit the default Fastfetch summary into a terminal narrower than 40 columns."""
import json
import sys
from pathlib import Path

BORDER = "{#0;38;2;157;143;184}"
ROSE = "{#1;38;2;235;188;186}"
CYAN = "{#1;38;2;156;207;216}"


def fit(config, width):
    modules = {m["type"]: m for m in config["modules"] if isinstance(m, dict)}
    rows = []
    config["modules"] = rows
    # A label, space and four characters for 100% are the smallest useful row.
    if width < 6:
        return config
    framed = width >= 10
    pad = " " if width >= 14 else ""
    left = BORDER + "│" + pad if framed else ""
    right = pad + BORDER + "│{#}" if framed else ""
    inner = width - (2 + 2 * len(pad) if framed else 0)

    def row(kind, label, value):
        rows.append(dict(modules[kind], key=left + CYAN + label, format=value + right))

    if framed:
        title = ""
        if width >= 23:
            title = ROSE + "{user-name>8}@{host-name<10}" + BORDER
        elif width >= 14:
            title = ROSE + " {user-name<8} " + BORDER
        span = 19 if width >= 23 else 10 if title else 0
        rows.append({"type": "title", "format": BORDER + "╭─" + title + "─" * (width - span - 3) + "╮{#}"})

    if width >= 17:
        label_width = 8 if width >= 26 else 5
        space = inner - label_width
        row("os", "OS".ljust(label_width), f"{{pretty-name<{space}}}")
        if space >= 12:
            row("kernel", "Kernel  " if label_width == 8 else "Kern ", f"{{release<{space}}}")
        shell = f"{{pretty-name<4}} {{version<{space - 5}}}" if space >= 12 else f"{{pretty-name<{space}}}"
        row("shell", "Shell   " if label_width == 8 else "Sh   ", shell)
        row("uptime", "Uptime  " if label_width == 8 else "Up   ", f"{{formatted<{space}}}")

    # Keep the percentages intact. Drop decimals, then capacities, as space runs out.
    digits = 1 if width >= 34 else 0
    config["display"]["size"] = {"ndigits": digits, "spaceBeforeUnit": "never"}
    for kind, label, short, prefix in (("memory", "Memory", "RAM", ""), ("disk", "Storage", "Disk", "size-")):
        if width < 16 or 28 <= width < 34:
            label = short if inner >= 9 else short[0]
        sizes = ""
        if width >= 28:
            field = 8 if digits else 6
            sizes = f"{{{prefix}used>{field}}}/{{{prefix}total<{field}}} "
            inner_label = inner - (2 * field + 2) - 4
        else:
            inner_label = inner - 4
        row(kind, label.ljust(inner_label), sizes + "{" + prefix + "percentage}")

    if framed:
        rows.append({"type": "custom", "format": BORDER + "╰" + "─" * (width - 2) + "╯{#}"})
    return config


if __name__ == "__main__":
    settings = json.loads(Path(__file__).with_name("config.jsonc").read_text())
    json.dump(fit(settings, int(sys.argv[1])), sys.stdout)
