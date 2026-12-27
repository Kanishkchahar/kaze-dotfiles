"""Manage only the Codex transcript speed. Never register the whole user config for removal."""
import re
import sys
import tempfile
import tomllib
from pathlib import Path

KEY = "mouse_scroll_speed"
SPEED = 3.0
SETTING = f"{KEY} = {SPEED}  # kaze-dotfiles"
HEADER = "[tui]  # kaze-dotfiles"


def insert_speed(text, nl):
    lines = text.splitlines(keepends=True)
    for index, line in enumerate(lines):
        if re.fullmatch(r"\[\s*tui\s*\]", line.partition("#")[0].strip()):
            if not line.endswith("\n"):
                lines[index] += nl
            lines.insert(index + 1, SETTING + nl)
            return "".join(lines)
    if text and not text.endswith("\n"):
        text += nl
    return text + HEADER + nl + SETTING + nl


def update(path, record, action, backup=None):
    if path.is_symlink() or path.parent.is_symlink() or (path.exists() and not path.is_file()):
        print(f"Skipping non-regular Codex config: {path}")
        return
    exists = path.exists()
    original = path.read_bytes() if exists else b""
    text = original.decode()
    config = tomllib.loads(text)
    tui = config.get("tui", {})
    if not isinstance(tui, dict):
        return
    nl = "\r\n" if "\r\n" in text else "\n"
    if action == "remove":
        if not record.is_file() or tui.get(KEY) != SPEED or SETTING + nl not in text:
            return
        new = text.replace(SETTING + nl, "", 1)
        del tui[KEY]
        if not tui and new.endswith(HEADER + nl):
            new = new.removesuffix(HEADER + nl)
            del config["tui"]
    else:
        if KEY in tui:
            return
        # Preserve comments, order and all unrelated TOML. Reparse before writing
        # so unusual layouts (inline tables, multiline strings) are safe to skip.
        new = insert_speed(text, nl)
        config.setdefault("tui", {})[KEY] = SPEED

    if tomllib.loads(new) != config:
        raise ValueError("cannot safely edit this TOML layout")
    if action == "preview":
        print(f"Would add Codex {KEY} = {SPEED} to {path}")
        return
    if action == "install":
        if exists:
            backup.parent.mkdir(parents=True, exist_ok=True)
            with backup.open("xb") as out:
                backup.chmod(0o600)
                out.write(original)
        record.write_text("existing" if exists else "created")
    elif not new and record.read_text() == "created":
        path.unlink()
        return

    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / path.name
        staged.write_bytes(new.encode())
        staged.chmod(0o600)
        if path.is_symlink() or path.exists() != exists or (exists and path.read_bytes() != original):
            raise ValueError("config changed during update")
        staged.replace(path)
    print(f"Updated Codex transcript scrolling in {path}")


if __name__ == "__main__":
    action, home, state, *backup = sys.argv[1:]
    if action not in {"preview", "install", "remove"}:
        sys.exit("Expected preview, install or remove")
    try:
        update(Path(home) / ".codex/config.toml", Path(state) / "codex-scroll",
               action, Path(backup[0]) / ".codex/config.toml" if backup else None)
    except (OSError, ValueError) as error:
        sys.exit(f"Skipped Codex scroll setting: {error}")
