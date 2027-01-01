# Installing Yoru Dolphin from Yoru Dotfiles

The theme, settings panel, tests and release notes live in [yoru-dolphin](https://github.com/Kanishkchahar/yoru-dolphin). This directory contains the launchers and a [release pin](release.sha256). The pin records the exact filename and SHA-256 of the source package.

| Command | Result |
| --- | --- |
| `./install.sh --all` | Install dotfiles, select Yoru Line icons and install Dolphin styling |
| `./install.sh --dolphin` | Include Dolphin styling and keep the current global icon selection |
| `./dolphin/install.py --dry-run` | Preview the pinned version without downloading or writing |
| `./dolphin/install.py --fetch-only` | Download and verify the release without installing |
| `./dolphin/install.py` | Build or update just Dolphin with the existing feature selection |
| `python3 dolphin/settings.py` | Launch Yoru Settings with PySide6 |
| `./dolphin/install.py --remove` | Restore the original Dolphin settings and files |

## Using v1.1.0

Run `python3 dolphin/settings.py` to preview presets or import and export settings. Under **Optional tools**, enable **Project bookmarks and badges** for the toolbar star and **Git status and badges** for the branch in the full-width status bar. **Yoru Tools** adds folder colors, duplicate review and media exports to the context menu. The new dialogs need PySide6. Video conversion also needs FFmpeg.

Daily GitHub checks in Settings are optional. They never install updates or change the dotfiles release pin.

## Offline use

The default archive location is `~/.cache/yoru-dotfiles/`. If set, `XDG_CACHE_HOME` replaces `~/.cache`. Every run checks the archive before launching the installer or settings. The launcher extracts a fresh copy into a temporary directory and removes it on exit.

Run `YORU_DOLPHIN_OFFLINE=1 ./dolphin/install.py` to require the cached archive. The same variable works for settings and removal. If the cache is missing or damaged, run `./dolphin/install.py --fetch-only` online first. Build dependencies must already be installed for offline builds. The offline flag applies only to Dolphin. Other dotfiles components may still need the network.

## Updating the pin

Develop Dolphin changes in the standalone repository. For a new release, verify the published source archive, review its matching checksum and replace `dolphin/release.sha256` with that checksum file. Use the named release asset rather than GitHub’s auto-generated tarball. Run the fetch command and test installation, settings and removal in a temporary home before committing. To roll back to a compatible earlier version, restore its pin and reinstall.

[Build requirements](https://github.com/Kanishkchahar/yoru-dolphin/blob/v1.1.0/dolphin/README.md#install) · [Optional tools](https://github.com/Kanishkchahar/yoru-dolphin/blob/v1.1.0/dolphin/README.md#optional-tools)
