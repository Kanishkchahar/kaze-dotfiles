"""Offline installer and project-launch tests. No network or system package changes."""
import os
import shutil
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Setup(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.home = base / "user home"
        self.home.mkdir()
        self.bin = base / "commands"
        self.bin.mkdir()
        # Only allow local file utilities and explicit stand-ins for external tools.
        for cmd in ("bash zsh python3 mkdir date id dirname install cmp cp mv rm find sort "
                    "tail grep touch realpath cat sha256sum cut flock head").split():
            executable = shutil.which(cmd)
            self.assertIsNotNone(executable, f"Missing test dependency: {cmd}")
            (self.bin / cmd).symlink_to(executable)
        self.env = dict(HOME=str(self.home), PATH=str(self.bin), LC_ALL="C",
                        GIT_CONFIG_NOSYSTEM="1", LOG=str(base / "calls"))
        self.stub("git", f'if [[ $1 == config ]]; then exec {shutil.which("git")} "$@"; fi\n'
                         '[[ $1 == clone ]] || exit 1\nmkdir -p "${!#}"')
        self.stub("getent", 'echo "tester:x:1000:1000::/tmp:wrong-shell"')
        for cmd in "sudo chsh bat kbuildsycoca6 yay curl".split():
            self.stub(cmd, 'echo "$0 $*" >> "$LOG"')
        for cmd in "starship lazygit btop nvim".split():
            self.stub(cmd, "exit 0")
        self.stub("kitty", 'printf "%s\\0" "$KITTY_PROJECT_DIR" "$@" > "$LOG"')
        self.repo = base / "checkout"
        self.repo.mkdir()
        for name in ("install.sh", "uninstall.sh", ".gitconfig", ".bashrc", ".zshrc"):
            shutil.copy(ROOT / name, self.repo)
        for name in ("bin", "shell", "dolphin", "kitty", "bat", "claude", "codex", "lazygit", "yazi"):
            shutil.copytree(ROOT / name, self.repo / name)
        relative = Path("icons/Yoru-Line/index.theme")
        (self.repo / relative).parent.mkdir(parents=True)
        shutil.copy(ROOT / relative, self.repo / relative)

    def stub(self, cmd, script):
        target = self.bin / cmd
        target.write_text("#!/usr/bin/env bash\n" + script + "\n")
        target.chmod(0o755)

    def invoke(self, program, *args, **env):
        result = subprocess.run([str(self.repo / program), *args], env={**self.env, **env},
                                cwd=self.home, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def test_dry_run(self):
        self.stub("pacman", "exit 1")
        result = self.invoke("install.sh", "--yes", "--dry-run")
        self.assertIn("kitty-project", result)
        self.assertIn("Would ask", result)
        self.assertNotIn("YoruPlaces", result)
        self.assertIn("YoruPlaces", self.invoke("install.sh", "--dry-run", "--dolphin"))
        preview = self.invoke("install.sh", "--all", "--dry-run")
        for item in ("YoruPlaces", "Would select Yoru Line", "breeze-icons"):
            self.assertIn(item, preview)
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertFalse(Path(self.env["LOG"]).exists())

    def kde_fixture(self):
        # Dolphin's own tests cover its build and preference management.
        (self.repo / "dolphin/install.py").write_text(
            'import os, sys\nwith open(os.environ["LOG"], "a") as log:\n'
            '    print("dolphin", *sys.argv[1:], file=log)\n')
        self.stub("kreadconfig6", '[[ $1 == --file && $4 == Icons && $6 == Theme ]] || exit 1\n'
                  'if [[ -f "$2" ]]; then cat "$2"; else echo "${!#}"; fi')
        self.stub("kwriteconfig6", '[[ $4 == Icons && $6 == Theme && $7 == --notify ]] || exit 1\n'
                  'if [[ $8 == --delete ]]; then rm -- "$2"; else echo "${!#}" > "$2"; fi')
        self.theme = self.home / ".config/kdeglobals"
        self.theme.parent.mkdir()

    def test_all_arch(self):
        self.stub("pacman", "exit 1")
        self.kde_fixture()
        self.theme.write_text("breeze-dark\n")
        icons = self.repo / "icons/Yoru-Line"
        (icons / "alias").symlink_to("index.theme")
        for _ in range(2):
            self.invoke("install.sh", "--all", "--yes")
            self.assertEqual(self.theme.read_text(), "Yoru-Line\n")
            self.assertFalse((self.home / ".local/share/plasma/plasmoids").exists())
        self.assertEqual((self.home / ".local/share/icons/Yoru-Line/alias").read_bytes(),
                         (icons / "index.theme").read_bytes())
        self.invoke("uninstall.sh", "--yes")
        log = Path(self.env["LOG"]).read_text()
        self.assertIn("dolphin breeze breeze-icons", log)
        self.assertIn("dolphin --remove", log)
        self.assertEqual(self.theme.read_text(), "breeze-dark\n")

    def test_icons_only_refreshes_plasma(self):
        self.stub("pacman", "exit 1")
        self.kde_fixture()
        self.theme.write_text("Yoru-Line\n")
        self.stub("busctl", 'echo "$*" >> "$LOG"')
        self.stub("xdg-user-dir", 'echo "$HOME/My Desktop"')
        desktop = self.home / "My Desktop"
        desktop.mkdir()
        (desktop / "Notes #1").touch()
        (desktop / ".hidden").touch()
        self.env["DBUS_SESSION_BUS_ADDRESS"] = "unix:path=/unused"
        log = Path(self.env["LOG"])
        self.invoke("install.sh", "--icons-only", "--dry-run")
        self.assertFalse(log.exists())
        self.invoke("install.sh", "--icons-only", "--yes")
        self.assertTrue((self.home / ".local/share/icons/Yoru-Line/index.theme").is_file())
        self.assertFalse((self.home / ".config/kitty").exists())
        calls = log.read_text().splitlines()
        self.assertEqual(len(calls), 2)
        self.assertIn("org.kde.KIconLoader iconChanged i 0", calls[0])
        self.assertIn("org.kde.KDirNotify FilesChanged as 2 desktop:/Notes %231", calls[1])
        self.assertIn("My Desktop/Notes %231", calls[1])
        self.assertNotIn(".hidden", calls[1])
        self.theme.write_text("breeze\n")
        self.invoke("install.sh", "--icons-only", "--yes")
        self.assertEqual(log.read_text().splitlines(), calls)
        self.assertEqual(self.theme.read_text(), "breeze\n")

    def test_all_fedora_preserves_personal_settings(self):
        self.stub("dnf", "exit 1")
        self.stub("rpm", "exit 1")
        self.kde_fixture()
        standalone = self.home / ".local/state/yoru-dolphin/installed.json"
        standalone.parent.mkdir(parents=True)
        standalone.touch()
        self.invoke("install.sh", "--yes", "--all")
        self.assertEqual(self.theme.read_text(), "Yoru-Line\n")
        self.theme.write_text("custom\n")
        self.invoke("uninstall.sh", "--yes")
        log = Path(self.env["LOG"]).read_text()
        self.assertIn("kf6-kio-devel", log)
        self.assertNotIn("dolphin --remove", log)
        self.assertEqual(self.theme.read_text(), "custom\n")

    def test_all_restore_inherited_icons(self):
        self.stub("pacman", "exit 1")
        self.kde_fixture()
        self.invoke("install.sh", "--yes", "--all")
        self.assertEqual(self.theme.read_text(), "Yoru-Line\n")
        self.invoke("uninstall.sh", "--yes")
        self.assertFalse(self.theme.exists())

    def test_arch(self):
        self.stub("pacman", "exit 1")
        self.lifecycle("pacman")

    def test_codex_scroll_default(self):
        self.stub("pacman", "exit 1")
        self.stub("codex", "exit 1")
        path = self.home / ".codex/config.toml"
        self.assertIn("mouse_scroll_speed", self.invoke("install.sh", "--dry-run"))
        self.assertFalse(path.exists())
        self.invoke("install.sh", "--yes")
        self.assertEqual(tomllib.loads(path.read_text()), {"tui": {"mouse_scroll_speed": 3.0}})
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.invoke("uninstall.sh", "--yes")
        self.assertFalse(path.exists())

    def test_codex_merge_and_uninstall(self):
        self.stub("pacman", "exit 1")
        path = self.home / ".codex/config.toml"
        path.parent.mkdir()
        original = b'# preferences\r\n[tui] # colors\r\ntheme = "user"\r\n[other]\r\nx = 1\r\n'
        path.write_bytes(original)
        self.invoke("install.sh", "--yes")
        installed = path.read_bytes()
        self.assertEqual(tomllib.loads(installed.decode())["tui"],
                         {"theme": "user", "mouse_scroll_speed": 3.0})
        self.invoke("install.sh", "--yes")
        self.assertEqual(path.read_bytes(), installed)
        backups = list(self.home.glob(".config/kitty-setup-backups/*/.codex/config.toml"))
        self.assertEqual([p.read_bytes() for p in backups], [original])
        path.write_bytes(installed.replace(b'"user"', b'"edited"'))
        self.invoke("uninstall.sh", "--yes")
        self.assertEqual(path.read_bytes(), original.replace(b'"user"', b'"edited"'))

    def test_codex_keep_personal_settings(self):
        self.stub("pacman", "exit 1")
        path = self.home / ".codex/config.toml"
        path.parent.mkdir()
        for text in ("tui.mouse_scroll_speed = 1.5\n", "[bad syntax", 'tui = { theme = "custom" }'):
            path.write_text(text)
            self.invoke("install.sh", "--yes")
            self.assertEqual(path.read_text(), text)
        path.write_text('model = "example"\n')
        self.invoke("install.sh", "--yes")
        self.assertIn("mouse_scroll_speed", path.read_text())
        edited = path.read_text().replace("3.0", "4.0")
        path.write_text(edited)
        self.invoke("uninstall.sh", "--yes")
        self.assertEqual(path.read_text(), edited)
        path.unlink()
        target = self.home / "personal.toml"
        target.write_text("[tui]\n")
        path.symlink_to(target)
        self.invoke("install.sh", "--yes")
        self.assertTrue(path.is_symlink())
        self.assertEqual(target.read_text(), "[tui]\n")

    def test_lazygit_only_upgrades_managed_config(self):
        self.stub("pacman", "exit 1")
        config = self.home / ".config/lazygit/config.yml"
        source = self.repo / "lazygit/config.yml"
        source.write_text("gui: {}\n")
        self.invoke("install.sh", "--yes")
        shutil.copy(ROOT / "lazygit/config.yml", source)
        self.invoke("install.sh", "--yes")
        self.assertIn("scrollHeight: 6", config.read_text())
        config.write_text("gui: {scrollHeight: 2}\n")
        self.invoke("install.sh", "--yes")
        self.assertEqual(config.read_text(), "gui: {scrollHeight: 2}\n")

    def test_fedora(self):
        self.stub("dnf", "exit 1")
        self.stub("rpm", "exit 1")
        self.lifecycle("dnf")

    def lifecycle(self, pm):
        bashrc = self.home / ".bashrc"
        bashrc.write_text("original\n")
        zshrc = self.home / ".zshrc"
        zshrc.symlink_to("existing-link")
        self.invoke("install.sh", "--yes")
        log = Path(self.env["LOG"]).read_text()
        self.assertIn("sudo " + pm, log)
        self.assertEqual((self.home / ".local/bin/update").exists(), pm == "pacman")
        icons = self.home / ".local/share/icons"
        self.assertEqual([p.name for p in icons.iterdir()], ["Yoru-Line"])
        self.assertIn("Name=Yoru Line", (icons / "Yoru-Line/index.theme").read_text())
        for theme in (".config/yazi/theme.toml", ".config/lazygit/config.yml",
                      ".claude/themes/kaze-nocturne.json", ".codex/themes/kaze-nocturne.tmTheme"):
            self.assertTrue((self.home / theme).is_file())
        for settings in (".claude/settings.json", ".codex/config.toml"):
            self.assertFalse((self.home / settings).exists())
        for name in ("colors.sh", "common.sh", "install-tools.bash"):
            self.assertTrue((self.home / ".config/kitty-setup/shell" / name).is_file())
        launcher = self.home / ".local/bin/kitty-project"
        self.assertTrue(os.access(launcher, os.X_OK))
        self.assertEqual(bashrc.read_bytes(), (ROOT / ".bashrc").read_bytes())
        self.invoke("install.sh", "--yes")
        self.assertEqual((self.home / ".gitconfig").read_text().count("kitty-setup.gitconfig"), 1)
        self.invoke("uninstall.sh", "--restore-latest")
        self.assertEqual(bashrc.read_text(), "original\n")
        theme = self.home / ".config/kitty/theme.conf"
        theme.write_text("custom")
        self.invoke("uninstall.sh", "--yes")
        self.assertFalse(launcher.exists())
        self.assertEqual(theme.read_text(), "custom")
        self.assertEqual(bashrc.read_text(), "original\n")
        self.assertTrue(zshrc.is_symlink())

    def test_workspace(self):
        session = self.home / ".config/kitty/sessions/dev.session"
        session.parent.mkdir(parents=True)
        shutil.copy(ROOT / "kitty/sessions/dev.session", session)
        directory = self.home / "project with 'quotes' & $HOME"
        directory.mkdir()
        (directory / ".git").touch()
        self.stub("fzf", "cat")
        log = Path(self.env["LOG"])
        for args in ([], [str(directory)]):
            self.invoke("bin/kitty-project", *args)
            self.assertEqual(log.read_bytes().decode().split("\0"),
                             [str(directory), "--detach", "--session", str(session), ""])
            log.unlink()
        self.stub("fzf", "exit 130")
        self.invoke("bin/kitty-project")
        self.assertFalse(log.exists())

    def test_shared_shell_commands(self):
        script = '''
            source "$1/shell/colors.sh"
            source "$1/shell/common.sh"
            kitty-project() { printf '<%s>' "$@"; }
            [[ $(dev) == '<.>' ]] || exit 1
            [[ $(dev "my project") == '<my project>' ]] || exit 2
            [[ $FZF_DEFAULT_OPTS == *bg:-1* ]] || exit 3
            _kitty_setup_alias_rows() { :; }
            _kitty_setup_insert() { captured=$1; }
            fzf() { grep -F "$choice" | head -n1; }
            choice='tree -a'
            search-cmds
            [[ $captured == 'tree -a' ]] || exit 4
            choice='Alt+P'
            search-cmds
            [[ $captured == 'tree -a' ]] || exit 5
        '''
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                subprocess.run([shell, "-c", script, shell, str(ROOT)], check=True,
                               cwd=self.home, env=self.env, capture_output=True, timeout=10)


if __name__ == "__main__":
    unittest.main()
