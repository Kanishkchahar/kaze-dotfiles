"""Invalidate KDE's icon loader and the Plasma Folder View item cache."""

from pathlib import Path
import shutil
import subprocess
from urllib.parse import quote


def emit(*args):
    subprocess.run(["busctl", "--user", "emit", *args], check=True, timeout=5)


def refresh():
    # The desktop group of KIconLoader is 0. Reloading it alone leaves
    # previously rendered Folder View decorations in place.
    emit("/KIconLoader", "org.kde.KIconLoader", "iconChanged", "i", "0")
    desktop = Path.home() / "Desktop"
    if shutil.which("xdg-user-dir"):
        path = subprocess.check_output(["xdg-user-dir", "DESKTOP"], text=True, timeout=5)
        desktop = Path(path.rstrip("\n"))
    if not desktop.is_absolute() or not desktop.is_dir() or desktop.samefile(Path.home()):
        return

    # KIO may track the virtual desktop URL or its local counterpart.
    # Use the same readable URL form as KDirNotify::emitFilesChanged.
    urls = []
    for item in desktop.iterdir():
        if item.name.startswith("."):
            continue
        name = quote(item.name, safe=" :@!$&'()*+,;=", errors="surrogateescape")
        urls.extend(("desktop:/" + name, item.as_uri().replace("%20", " ")))
        if len(urls) >= 100:
            emit("/", "org.kde.KDirNotify", "FilesChanged", "as", str(len(urls)), *urls)
            urls.clear()
    if urls:
        emit("/", "org.kde.KDirNotify", "FilesChanged", "as", str(len(urls)), *urls)


if __name__ == "__main__":
    refresh()
