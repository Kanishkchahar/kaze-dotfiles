"""Offline installer and project-launch tests. No network or system package changes."""
import json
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
        for name in ("bin", "lib", "shell", "kitty", "bat", "claude", "codex", "lazygit", "yazi", "fastfetch"):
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
        preview = self.invoke("install.sh", "--all", "--dry-run")
        self.assertIn("Would select Yoru Line", preview)
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertFalse(Path(self.env["LOG"]).exists())

    def kde_fixture(self):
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
        self.assertNotIn("breeze-icons", log)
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
        self.invoke("install.sh", "--yes", "--all")
        self.assertEqual(self.theme.read_text(), "Yoru-Line\n")
        self.theme.write_text("custom\n")
        self.invoke("uninstall.sh", "--yes")
        log = Path(self.env["LOG"]).read_text()
        self.assertNotIn("kf6-kio-devel", log)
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

    def test_legacy_update_symlink(self):
        self.stub("pacman", "exit 1")
        folder = self.home / ".local/bin"
        folder.mkdir(parents=True)
        target = folder / "update-system"
        alias = folder / "update"
        alias.symlink_to(target)
        target.write_text("personal script")
        self.invoke("install.sh", "--yes")
        self.assertEqual(target.read_text(), "personal script")
        target.write_text("# update-system.conf and lib/yoru/update_ui.py")
        self.invoke("install.sh", "--yes")
        self.assertTrue(alias.is_symlink())
        self.assertEqual(alias.read_bytes(), (ROOT / "bin/update").read_bytes())
        self.assertTrue(os.access(alias, os.X_OK))

    def test_fedora(self):
        self.stub("dnf", "exit 1")
        self.stub("rpm", "exit 1")
        self.lifecycle("dnf")

    def lifecycle(self, pm):
        local = self.home / ".config/yoru"
        local.mkdir(parents=True)
        for shell in ("bash", "zsh"):
            (local / f"local.{shell}").write_text("export KITTY_SETUP_FASTFETCH=0\n")
        bashrc = self.home / ".bashrc"
        bashrc.write_text("original\n")
        zshrc = self.home / ".zshrc"
        zshrc.symlink_to("existing-link")
        self.invoke("install.sh", "--yes")
        log = Path(self.env["LOG"]).read_text()
        self.assertIn("sudo " + pm, log)
        self.assertEqual((self.home / ".local/bin/update").exists(), pm == "pacman")
        self.assertEqual((self.home / ".local/lib/yoru/update_ui.py").exists(), pm == "pacman")
        self.assertEqual((self.home / ".local/lib/yoru/update_nvim.lua").exists(), pm == "pacman")
        picker = self.home / ".local/lib/yoru/project_picker.py"
        self.assertEqual(picker.read_bytes(), (ROOT / "lib/yoru/project_picker.py").read_bytes())
        commands = self.home / ".local/lib/yoru/command_picker.py"
        self.assertEqual(commands.read_bytes(), (ROOT / "lib/yoru/command_picker.py").read_bytes())
        files = self.home / ".local/lib/yoru/file_picker.py"
        self.assertEqual(files.read_bytes(), (ROOT / "lib/yoru/file_picker.py").read_bytes())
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
        for shell in ("bash", "zsh"):
            self.assertEqual((local / f"local.{shell}").read_text(), "export KITTY_SETUP_FASTFETCH=0\n")
        for name in ("config.jsonc", "narrow.py", "config-full.jsonc", "config-compact.jsonc"):
            installed = self.home / ".config/fastfetch" / name
            self.assertEqual(installed.read_bytes(), (ROOT / "fastfetch" / name).read_bytes())
        self.assertEqual((self.home / ".gitconfig").read_text().count("kitty-setup.gitconfig"), 1)
        self.invoke("uninstall.sh", "--restore-latest")
        self.assertEqual(bashrc.read_text(), "original\n")
        theme = self.home / ".config/kitty/theme.conf"
        theme.write_text("custom")
        self.invoke("uninstall.sh", "--yes")
        self.assertFalse(launcher.exists())
        self.assertFalse(picker.exists())
        self.assertFalse(commands.exists())
        self.assertEqual(theme.read_text(), "custom")
        self.assertEqual(bashrc.read_text(), "original\n")
        self.assertTrue(zshrc.is_symlink())

    def assert_picker_highlight(self, options):
        self.assertIn("--highlight-line", options)
        self.assertIn("bg:-1,bg+:#514071,preview-bg:-1,gutter:-1", options)
        self.assertIn("fg+:#ffffff:bold", options)
        self.assertIn("hl+:#ffda88:bold", options)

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

    def test_recent_projects_and_highlighted_picker(self):
        session = self.home / ".config/kitty/sessions/dev.session"
        session.parent.mkdir(parents=True)
        session.touch()
        root = self.home / "projects"
        first = root / "a-project"
        recent = root / "z-project 'quoted'\t&\n$HOME"
        for directory in (first, recent):
            directory.mkdir(parents=True)
            (directory / ".git").touch()
        self.stub("fzf", 'printf "%s\\n" "$@" > "$HOME/options"\nhead -n1')
        log = Path(self.env["LOG"])
        state = self.home / ".local/state/yoru/projects"
        self.invoke("bin/kitty-project", str(recent))
        self.assertEqual(state.read_bytes(), os.fsencode(recent) + b"\0")
        self.assertEqual(state.stat().st_mode & 0o077, 0)
        self.invoke("bin/kitty-project")
        self.assertEqual(log.read_bytes().split(b"\0")[0], os.fsencode(recent))
        options = (self.home / "options").read_text()
        self.assert_picker_highlight(options)
        self.assertIn("ctrl-/:toggle-preview", options)
        self.invoke("bin/kitty-project", YORU_PROJECT_HISTORY="0")
        self.assertEqual(log.read_bytes().split(b"\0")[0], os.fsencode(first))
        self.assertEqual(state.read_bytes(), os.fsencode(recent) + b"\0")
        self.invoke("bin/kitty-project", KITTY_PROJECT_ROOTS=str(first))
        self.assertEqual(log.read_bytes().split(b"\0")[0], os.fsencode(first))

    def test_picker_git_preview(self):
        worktree = self.home / "sample"
        worktree.mkdir()
        (worktree / "pyproject.toml").touch()
        (worktree / "bad\x1b[2Jname").touch()
        self.stub("git", r"""
            case " $* " in
                *" status "*) printf '## topic...origin/topic\0R  new\0old\0 M file\0?? temp\0UU clash\0' ;;
                *" log "*) printf 'a123\0yesterday\0Safe subject\033[2J\n' ;;
            esac
        """)
        out = subprocess.check_output(
            ["python3", "-I", str(self.repo / "lib/yoru/project_picker.py"), "preview",
             os.fsencode(worktree).hex()], env={**self.env, "FZF_PREVIEW_COLUMNS": "100"},
            text=True, timeout=5)
        for text in ("Python", "topic", "1 staged", "1 modified", "1 new",
                     "1 conflicted", "Safe subject", "pyproject.toml"):
            self.assertIn(text, out)
        self.assertNotIn("\x1b[2J", out)
        self.assertNotIn("\x1b[48;", out)

    def test_command_picker_in_bash_and_zsh(self):
        helper = self.home / ".local/lib/yoru/command_picker.py"
        helper.parent.mkdir(parents=True)
        shutil.copy(ROOT / "lib/yoru/command_picker.py", helper)
        self.stub("fzf", r"""
            printf '%s\n' "$@" > "$HOME/options"
            [[ $CHOICE != cancel ]] || exit 130
            grep -F "$CHOICE" | head -n1
        """)
        script = r"""
            source "$1/shell/common.sh"
            _kitty_setup_alias_rows() { printf 'Custom Alias | sayhello | alias echo hello\n'; }
            _kitty_setup_insert() { captured=$1; }
            export CHOICE='tree -a'
            search-cmds "tree"
            [[ $captured == 'tree -a' ]] || exit 4
            CHOICE='rg <query>'
            search-cmds
            [[ $captured == rg ]] || exit 5
            CHOICE=sayhello
            search-cmds
            [[ $captured == sayhello ]] || exit 6
            CHOICE='Alt+P'
            search-cmds
            [[ $captured == sayhello ]] || exit 7
            CHOICE=cancel
            search-cmds
            [[ $captured == sayhello ]] || exit 8
        """
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result = subprocess.run([shell, "-c", script, shell, str(ROOT)],
                                        cwd=self.home, env=self.env, text=True,
                                        capture_output=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Kitty Shortcut", result.stdout)
                self.assertNotIn("Traceback", result.stderr)
        options = (self.home / "options").read_text()
        self.assertIn("ctrl-f:reload-sync", options)
        self.assert_picker_highlight(options)
        recent = self.home / ".local/state/yoru/commands/recent"
        self.assertEqual(json.loads(recent.read_text()), ["Alt+P", "sayhello", "rg <query>", "tree -a"])
        self.assertEqual(recent.stat().st_mode & 0o077, 0)

    def test_command_favorites_and_preview(self):
        data = self.home / "catalog.json"
        data.write_text(json.dumps({"gs": ["Git", "git status — Check changes"],
                                    "demo": ["Custom Alias", "alias touch should-not-run"]}))
        def run(action, name):
            return subprocess.check_output(
                ["python3", "-I", str(self.repo / "lib/yoru/command_picker.py"), action,
                 name.encode().hex()], cwd=self.home, text=True, timeout=5,
                env={**self.env, "YORU_COMMANDS": str(data)})
        out = run("preview", "gs")
        for word in ("git status", "EXAMPLES", "SAMPLE OUTPUT", "gs -sb"):
            self.assertIn(word, out)
        self.assertNotIn("\x1b[48;", out)
        self.assertIn("touch should-not-run", run("preview", "demo"))
        self.assertFalse((self.home / "should-not-run").exists())
        self.assertIn("demo", run("star", "demo").splitlines()[0])
        favorites = self.home / ".local/state/yoru/commands/favorites"
        self.assertEqual(json.loads(favorites.read_text())[0], "demo")
        self.assertNotIn("touch", favorites.read_text())
        self.assertIn("gs", run("star", "demo").splitlines()[0])
        self.assertNotIn("demo", json.loads(favorites.read_text()))

    def test_finder_rows_and_preview(self):
        from lib.yoru.file_picker import file_row

        self.assertEqual(file_row("my app.py").split("\t")[1], "my app.py")
        self.assertEqual(file_row("-option").split("\t")[1], "./-option")
        for bad in ("two\nlines", "escape\x1b[31m", "tab\there", "trailing "):
            self.assertIsNone(file_row(bad))
        helper = ROOT / "lib/yoru/file_picker.py"
        sample = self.home / "my app.py"
        for content, kind in [(b"print(42)\nprint(23)", b"2 lines"),
                              (b"binary\x00hidden", b"Binary")]:
            sample.write_bytes(content)
            out = subprocess.check_output(
                ["python3", "-I", helper, "preview", sample], env=self.env, timeout=5)
            self.assertIn(kind, out)
            self.assertNotIn(b"hidden", out)

    def test_shared_shell_commands(self):
        script = '''
            source "$1/shell/colors.sh"
            source "$1/shell/common.sh"
            kitty-project() { printf '<%s>' "$@"; }
            [[ $(dev) == '<.>' ]] || exit 1
            [[ $(dev "my project") == '<my project>' ]] || exit 2
            echo "$FZF_DEFAULT_OPTS" > "$HOME/options"
            [[ $FZF_CTRL_R_OPTS == *History* && $FZF_CTRL_R_OPTS == *--wrap* ]] || exit 6
            [[ $FZF_CTRL_R_OPTS == *"Enter Insert"* && $FZF_CTRL_R_OPTS == *"Esc Cancel"* ]] || exit 7
            [[ $FZF_DEFAULT_OPTS != *History* && $FZF_CTRL_R_OPTS != *--preview* ]] || exit 8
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
                self.assert_picker_highlight((self.home / "options").read_text())


if __name__ == "__main__":
    unittest.main()
