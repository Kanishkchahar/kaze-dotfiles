"""Offline tests for the Arch updater. Only stubs can act as package managers."""
import fcntl
import os
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lib.yoru import update_ui

BIN = Path(__file__).resolve().parents[1] / "bin"


class Updater(unittest.TestCase):
    def test_default_rows_restore_terminal_background_after_panels(self):
        panel = update_ui.paint("step", bg=update_ui.PANEL)
        self.assertIn(update_ui.color(update_ui.PANEL, True), panel)
        self.assertTrue(update_ui.paint("log").endswith("\x1b[49mlog"))
        self.assertTrue(update_ui.row(5, panel).endswith("\x1b[49m "))

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.tools = self.home / "tools"
        self.tools.mkdir()
        for name in ("bash mktemp awk cat rm sed sleep dirname basename flock chmod date mkdir "
                     "find head tail sort cut seq uname df grep tr").split():
            executable = shutil.which(name)
            self.assertIsNotNone(executable, f"Missing test dependency: {name}")
            (self.tools / name).symlink_to(executable)
        self.env = dict(HOME=tmp.name, PATH=str(self.tools), TMPDIR=tmp.name,
                        TERM="xterm-kitty", LANG="C.UTF-8", SHELL=shutil.which("bash"))
        self.stub("tput", "echo 100")
        self.stub("clear", "exit 0")
        self.stub("systemctl", "exit 0")
        for cmd in ["pacman", "sudo", "checkupdates", "yay", "flatpak", "curl", "ping"]:
            self.stub(cmd, 'echo "$0 $*" >> "$HOME/unexpected"; exit 99')

    def stub(self, command, body):
        path = self.tools / command
        path.write_text("#!/usr/bin/env bash\n" + body + "\n")
        path.chmod(0o755)

    def invoke(self, *args, tty=False, status=0, **env):
        command = [str(BIN / args[0]), *args[1:]]
        if tty:
            script = shutil.which("script")
            self.assertIsNotNone(script, "Missing test dependency: script")
            command = [script, "-qec", shlex.join(command), "/dev/null"]
        result = subprocess.run(command, env={**self.env, **env}, cwd=self.home,
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
        self.assertFalse((self.home / "unexpected").exists())
        self.assertEqual(result.returncode, status, result.stdout[-600:] + result.stderr)
        return result.stdout, result.stderr

    def interactive(self, *args, keys=b"", status=0, cols=150, **env):
        (self.tools / "python3").symlink_to(shutil.which("python3"))
        size = f"{shutil.which('stty')} rows 37 cols {cols}"
        command = shlex.join([str(BIN / "update"), *args])
        result = subprocess.run(
            [shutil.which("script"), "-qec", f"{size}; {command}", "/dev/null"],
            env={**self.env, **env}, cwd=self.home, input=keys, capture_output=True, timeout=10,
        )
        self.assertFalse((self.home / "unexpected").exists())
        self.assertNotIn(b"Traceback", result.stdout)
        self.assertEqual(result.returncode, status, result.stdout[-600:] + result.stderr)
        return result.stdout

    def test_plain_update_stops_on_system_failure(self):
        self.stub("yay", 'echo "$@"; exit 17')
        out, _ = self.invoke("update", status=17)
        self.assertIn(b"yay -Syu", out)
        self.assertIn(b"0 passed", out)
        history, _ = self.invoke("update", "--logs")
        self.assertIn(b"ERROR: yay -Syu (exit 17)", history)

    def test_plain_update_pacman_fallback(self):
        (self.tools / "yay").unlink()
        self.stub("sudo", 'echo "$@" > "$HOME/system"')
        self.stub("flatpak", '[[ $* == update ]]')
        self.invoke("update")
        self.assertEqual((self.home / "system").read_text(), "pacman -Syu\n")

    def test_plain_update_preview(self):
        out, _ = self.invoke("update", "--dry-run")
        self.assertIn(b"yay -Syu", out)
        self.assertIn(b"flatpak update", out)
        self.assertFalse((self.home / ".local").exists())

    def test_plain_update_tools_and_partial_failure(self):
        for name in ("yay", "pipx", "npm", "uv", "code", "nvim", "git", "rustup", "gh"):
            self.stub(name, f'echo "{name} $*" >> "$HOME/log"')
        for directory in ("nvim/lazy", "gh/extensions"):
            (self.home / ".local/share" / directory).mkdir(parents=True)
        (self.home / ".zsh/fzf-tab/.git").mkdir(parents=True)
        self.stub("flatpak", "exit 9")
        _, err = self.invoke("update", status=1)
        self.assertIn(b"flatpak update (exit 9)", err)
        self.assertEqual((self.home / "log").read_text().splitlines(), [
            "yay -Syu", "uv tool upgrade --all", "pipx upgrade-all", "npm update --global",
            "rustup update", "gh extension upgrade --all",
            "nvim --headless +lua dofile(vim.env.YORU_NVIM_FILE) +cquit", f"git -C {self.home}/.zsh/fzf-tab pull --ff-only",
        ])

    @unittest.skipUnless(shutil.which("nvim"), "needs Neovim")
    def test_headless_editor_reports_plugin_and_registry_failures(self):
        # Load a local fixture instead of the user's editor or any network clients.
        fixture = self.home / "init.lua"
        fixture.write_text("""
            local failure = vim.env.FAIL_STEP
            vim.api.nvim_create_user_command("Lazy", function() end, {bang=true, nargs=1})
            local task = {has_errors=function() return failure == "plugins" end}
            package.loaded["lazy.core.config"] = {plugins={example={_={tasks={task}}}}}
            package.loaded["lazy"] = {load=function() end}
            package.loaded["mason-registry"] = {
              update=function(cb) vim.schedule(function() cb(failure ~= "tools") end) end,
              get_installed_packages=function()
                return {{name="sample", get_latest_version=function() return "2" end,
                         get_installed_version=function() return "1" end,
                         is_installable=function() return true end}}
              end
            }
            vim.api.nvim_create_user_command("MasonInstall", function(opts)
              print("Upgrading " .. opts.args)
            end, {nargs=1})
        """)
        self.stub("yay", "exit 0")
        self.stub("flatpak", "exit 0")
        self.stub("nvim", f'exec {shlex.quote(shutil.which("nvim"))} -i NONE -u "$HOME/init.lua" "$@"')
        for name in ("lazy/mason.nvim", "mason/packages"):
            (self.home / ".local/share/nvim" / name).mkdir(parents=True)
        for fail in ("", "plugins", "tools"):
            with self.subTest(fail=fail):
                out, err = self.invoke("update", FAIL_STEP=fail, status=int(bool(fail)))
                if fail:
                    label = "Lazy plugins" if fail == "plugins" else "Mason tools"
                    self.assertIn(f"Neovim · {label} (exit 1)".encode(), err)
                else:
                    self.assertIn(b"4 passed", out)
                if fail != "tools":
                    self.assertIn(b"Upgrading sample", out + err)

    def test_plain_options_and_config(self):
        config = self.home / ".config/update-system.conf"
        config.parent.mkdir()
        config.write_text("AUR_HELPER=paru\n")
        self.stub("paru", '[[ $* == "-Syu --noconfirm" ]] || exit 5')
        self.stub("flatpak", '[[ $* == "update -y" ]] || exit 5')
        opts = ("update", "--no-animation", "--yes")
        preview, _ = self.invoke(*opts, "--dry-run")
        self.assertIn(b"paru -Syu --noconfirm", preview)
        self.assertIn(b"flatpak update -y", preview)
        self.assertFalse((self.home / ".local").exists())
        out, _ = self.invoke(*opts)
        self.assertIn(b"2 passed", out)
        history, _ = self.invoke("update", "--logs")
        self.assertIn(b"RESULT: paru -Syu --noconfirm", history)
        self.assertIn(b"0 failed", history)

    def test_lock_covers_plain_and_full(self):
        lock = self.home / f"update-system-{os.getuid()}.lock"
        with lock.open("w") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            for args in ((), ("--full",)):
                out, err = self.invoke("update", *args, status=1, XDG_RUNTIME_DIR=str(self.home))
                self.assertIn(b"already running", out + err)
            self.invoke("update", "--dry-run", XDG_RUNTIME_DIR=str(self.home))

    def test_retry_only_failed_command(self):
        self.stub("yay", 'echo upgrade >> "$HOME/calls"')
        self.stub("flatpak", 'echo flatpak >> "$HOME/calls"; [[ -f $HOME/once ]] || { : > "$HOME/once"; exit 5; }')
        out = self.interactive(keys=b"y\n")
        self.assertIn(b"Retry this step", out)
        self.assertIn(b"2 passed", out)
        self.assertEqual((self.home / "calls").read_text().splitlines(), ["upgrade", "flatpak", "flatpak"])

    def test_dashboard_resize_retains_prompt(self):
        ui = update_ui.Dashboard(False, True)
        ui.mode = "run"
        ui.height = 8
        ui.size = os.terminal_size((120, 30))
        with patch("os.get_terminal_size", return_value=os.terminal_size((100, 29))), patch("os.write") as write:
            ui.draw()
        self.assertEqual(ui.mode, "small")
        self.assertEqual(ui.height, 0)
        write.assert_called_once_with(3, b"\0337\033[r\0338")

    def test_history_controls_and_escape_safety(self):
        state = self.home / ".local/state/update-system"
        state.mkdir(parents=True)
        older = state / "update-past.log"
        older.write_text("[09:00:01] OK: Older entry\n")
        newer = state / "update-recent.log"
        newer.write_text("[10:00:00] SECTION: Keyring...\n"
                         "[10:00:01] OK: Updated\n"
                         "[10:00:02] RESULT: Keyring · ok · 2s\n"
                         "[10:00:03] WARN: Check mirrors\n"
                         "[10:00:04] FAILED UNIT: sample.service\n"
                         "raw-only data\x1b]52;c;Zg==\x07\n")
        os.utime(older, (1, 1))
        out = self.interactive("--logs", keys=b"w/sample\ncr[]q")
        self.assertIn(b"Run history   /   Events", out)
        self.assertIn(b"Run history   /   Issues", out)
        self.assertIn(b"1 warning", out)
        self.assertIn(b"1 error", out)
        self.assertIn(b"Failed unit", out)
        self.assertIn(b"  / sample", out)
        self.assertIn(b"raw-only data", out)
        self.assertIn(b"Older entry", out)
        self.assertNotIn(b"\x1b]52;", out)
        self.assertEqual(sorted(state.iterdir()), [older, newer])

    def test_launch_checks_and_refresh(self):
        self.stub("systemctl", '[[ $1 == --user ]] && exit 0; echo test.service')
        self.stub("checkupdates", "echo app; echo browser")
        self.stub("yay", '[[ $1 == -Qua ]] && exit 1')
        self.stub("flatpak", '[[ $1 == remote-ls ]] && echo org.example.Test')
        checks = update_ui.LaunchChecks()
        self.addCleanup(checks.close)
        for expected in (["2", "0", "1"], ["2", "?", "1"]):
            with patch.dict(os.environ, self.env, clear=True):
                checks.start(BIN / "check-updates")
                for proc, _ in checks.jobs.values():
                    proc.wait(timeout=3)
                checks.poll()
            self.assertEqual(checks.pending, expected)
            self.assertEqual(checks.failed, ["1", "0"])
            self.stub("yay", "exit 9")
        self.assertFalse((self.home / "unexpected").exists())

    def test_small_dashboard_fits(self):
        ui = update_ui.Dashboard(False, False)
        ui.event("header", ["yay", "40G", "2026-12-31 01:20"])
        ui.event("menu", ["0", *(["1Full Update"] * 7), *(["Example"] * 7)])
        ui.checks.set_result(2, 1, b"12345 unknown unavailable")
        for width, height in [(64, 20), (80, 24), (110, 28)]:
            rows = ui.lines(width, height)
            self.assertLess(len(rows), height)
            self.assertTrue(all(update_ui.cells(update_ui.ANSI.sub("", x)) < width for x in rows))
            self.assertIn("Refresh", rows[-1])
        self.assertEqual(ui.checks.pending, ["12345", "?", "–"])

    def test_summary_uses_local_inventory_and_logs_changes(self):
        self.stub("sudo", "exit 0")
        self.stub("curl", "exit 0")
        self.stub("pacman", """
            [[ $1 == -Q ]] || exit 1
            echo 'unchanged 1'
            if [[ -e $HOME/upgraded ]]; then
                echo 'browser 2.0'; echo 'extra 3.0'
            else
                echo 'browser 1.0'
            fi
        """)
        self.stub("yay", r"""
            [[ $1 == -Pw ]] && exit 0
            printf 'browser  7.2 MiB    3.8 MiB/s  00:12 [###---------]  25%%\r'
            printf 'browser downloading...\r(1/2) upgrading browser\n(2/2) installing extra\n'
            : > "$HOME/upgraded"
        """)
        self.stub("flatpak", """
            if [[ $1 == list ]]; then
                [[ $2 == --columns=ref,active,installation ]] || exit 2
                ref=abc
                [[ -e $HOME/flat ]] && ref=def
                echo "org.app/x86_64/stable $ref user"
            elif [[ $1 == update ]]; then
                : > "$HOME/flat"
            fi
        """)
        (self.tools / "sleep").unlink()
        self.stub("sleep", f'[[ $1 == 50 ]] && set -- 1\nexec {shutil.which("sleep")} "$@"')
        out = self.interactive("--selective", "--yes", "--no-animation")
        self.assertIn(b"ETA 00:12", out)
        self.assertIn(update_ui.color(update_ui.BLUE).encode() + b"browser downloading...", out)
        self.assertIn(update_ui.color(update_ui.MINT).encode() + b"(1/2) upgrading browser", out)
        for text in ("1 updated · 1 new", "1 updated · 0 new", "1.0 → 2.0",
                     "Reclaimed on /", "Duration", "Reboot"):
            self.assertIn(text.encode(), out)
        state = self.home / ".local/state/update-system"
        log, = state.glob("update-*.log")
        self.assertIn("PACKAGE: Flatpak  ↑ org.app/x86_64/stable [user]  abc → def", log.read_text())
        self.assertNotIn("unchanged", log.read_text())
        self.assertNotIn("\x1b", log.read_text())
        self.assertEqual(update_ui.History(state).counts["PKG"], 3)

    def test_empty_history_returns_to_menu(self):
        for cmd in ("checkupdates", "yay", "flatpak"):
            self.stub(cmd, "exit 0")
        out = self.interactive("--menu", keys=b"6qq", cols=80)
        for text in (b"PENDING", b"ROOT /", b"HEALTH", b"No maintenance logs yet"):
            self.assertIn(text, out)
        self.assertGreaterEqual(out.count(b"Full Update"), 2)

    def test_history_plain_output(self):
        state = self.home / ".local/state/update-system"
        state.mkdir(parents=True)
        (state / "update-1.log").write_text("[10:00:00] OK: done\n")
        self.assertEqual(self.invoke("update", "--logs"), (b"[10:00:00] OK: done\n", b""))

    def test_styled_package_preview(self):
        self.stub("checkupdates", "echo 'test-app 1.2 -> 1.3'")
        self.stub("yay", "exit 1")
        self.stub("flatpak", "echo org.example.Client")
        out = self.interactive("--list", cols=80)
        for field in (b"READ ONLY", b"test-app", b"1.2", b"1.3", b"org.example.Client"):
            self.assertIn(field, out)

    def test_direct_check_preserves_plain_and_counts_formats(self):
        (self.tools / "python3").symlink_to(shutil.which("python3"))
        self.stub("checkupdates", "echo 'kitty 1.0 -> 1.1'")
        self.stub("yay", "echo 'yay 2 -> 3'")
        self.stub("flatpak", "echo org.example.Client")
        styled, _ = self.invoke("check-updates", tty=True, COLUMNS="93")
        self.assertIn(b"\x1b[49m", styled)
        plain = update_ui.ANSI.sub("", styled.decode())
        for field in ("3 available", "Installed", "Available", "Update ready",
                      "3 sources checked", "kitty", "1.0", "1.1", "org.example.Client"):
            self.assertIn(field, plain)
        self.assertTrue(all(update_ui.cells(line) < 93 for line in plain.splitlines()))
        expected = ("Pending updates: Arch 1 · AUR 1 · Flatpak 1\n"
                    "\nArch updates\n  kitty 1.0 -> 1.1\n\nAUR updates\n  yay 2 -> 3\n"
                    "\nFlatpak updates\n  org.example.Client\n").encode()
        self.assertEqual(self.invoke("check-updates"), (expected, b""))
        for opts in ({"NO_COLOR": "1"}, {"TERM": "dumb"}):
            out, _ = self.invoke("check-updates", tty=True, **opts)
            self.assertEqual(out.replace(b"\r\n", b"\n"), expected)
        out, _ = self.invoke("check-updates", "--counts", tty=True)
        self.assertEqual(out.strip(), b"1 1 1")

    def test_direct_check_partial_and_empty(self):
        (self.tools / "python3").symlink_to(shutil.which("python3"))
        self.stub("checkupdates", "exit 2")
        self.stub("yay", "echo secret-partial; exit 7")
        (self.tools / "flatpak").unlink()
        out, _ = self.invoke("check-updates", tty=True, status=1, COLUMNS="42")
        for label in (b"unknown", b"unavailable", b"Incomplete results", b"1 source checked"):
            self.assertIn(label, out)
        self.assertNotIn(b"secret-partial", out)
        self.assertNotIn(b"No pending updates", out)
        self.stub("yay", "exit 1")
        out, _ = self.invoke("check-updates", tty=True, COLUMNS="42")
        self.assertIn(b"No pending updates", out)
        self.assertNotIn(b"Incomplete results", out)

    def test_direct_check_long_names_and_versions(self):
        name = "app-" + "x" * 86
        version = "2026.12345.r4567.gabcdef1234-1"
        (self.home / "Arch").write_text(f"\x1b[31m{name}\x1b[0m 1 -> {version}\n")
        for width in (24, 40, 64, 70, 92, 116):
            lines = list(update_ui.pending_lines(self.home, ["1", "0", "unavailable"], width))
            plain = [update_ui.ANSI.sub("", line) for line in lines]
            self.assertTrue(all(update_ui.cells(line) <= width for line in plain), plain)
            self.assertNotIn("\x1b[31m", "".join(lines))
            joined = "".join(line.strip() for line in plain)
            self.assertIn(name, joined)
            self.assertIn(version, joined)

    def test_menu_to_selective_and_cancel(self):
        out = self.interactive("--menu", "--dry-run", keys=b"j\n jq")
        self.assertIn(b"Full Update", out)
        self.assertIn(b"Select components   4/7", out)
        self.assertIn(b"Select components   3/7", out)
        self.assertIn(b"Selective update cancelled", out)
        self.assertIn(b"\x1b[?25h", out)

    def test_dashboard_dry_run(self):
        out = self.interactive("--menu", "--dry-run", "--yes", keys=b"1")
        for name in [b"CPU", b"RAM", b"DISK /", b"SYSTEM RX", b"RUN STATISTICS"]:
            self.assertIn(name, out)
        self.assertIn(b"7/7 steps finished", out)
        self.assertIn(b"DRY RUN   /   SUMMARY", out)
        self.assertIn(b"No update steps were applied", out)
        self.assertIn(b"\x1b[r", out)
        self.assertFalse((self.home / ".local/state/update-system").exists())

    def test_no_color_uses_normal_output(self):
        out = self.interactive("--full", "--yes", "--dry-run", NO_COLOR="1")
        self.assertNotIn(b"SYSTEM RX", out)
        self.assertNotIn(b"\x1b[38;2;", out)
        self.assertIn(b"RUN SUMMARY", out)

    def test_dashboard_retains_foreground_prompt_and_error(self):
        self.stub("sudo", "exit 0")
        self.stub("curl", "exit 0")
        self.stub("pacman", """
            [[ $1 == -Q ]] || exit 1
            if [[ -e $HOME/partial ]]; then echo 'app 2'; else echo 'app 1'; fi
        """)
        self.stub("yay", """
            [[ $1 == -Pw ]] && exit 0
            [[ -t 0 && -t 1 ]] || exit 90
            printf 'Proceed? '
            read -r reply
            [[ $reply == test-input ]] || exit 91
            : > "$HOME/partial"
            sleep 0.6
            exit 7
        """)
        (self.tools / "sleep").unlink()
        self.stub("sleep", f'[[ $1 == 50 ]] && set -- 1\nexec {shutil.which("sleep")} "$@"')
        out = self.interactive("--selective", "--yes", keys=b"test-input\n", status=1)
        self.assertIn(b"Proceed?", out)
        self.assertIn(b"exit code: 7", out)
        self.assertIn("1 updated · 0 new".encode(), out)
        self.assertIn("1 → 2".encode(), out)
        self.assertIn(b"SUMMARY   /   ERRORS", out)
        self.assertIn(b"\x1b[r", out)

    def test_resource_values_and_missing_data(self):
        stat = self.home / "stat"
        stat.write_text("cpu  100 50 10 700 100 20 10 10 90 30\ncpu0 1 2 3\n")
        ticks = update_ui.cpu_ticks(stat)
        self.assertEqual(ticks, (1000, 800))
        self.assertEqual(update_ui.cpu_usage(ticks, (1100, 865)), 35)
        for sample in (None, ticks, (1001, 802), (20, 10)):
            self.assertIsNone(update_ui.cpu_usage(ticks, sample))
        stat.write_text("MemTotal: 1000 kB\nMemAvailable: 350 kB\n")
        self.assertEqual(update_ui.memory_usage(stat), 65)
        self.assertIsNone(update_ui.cpu_ticks(stat))
        self.assertIsNone(update_ui.memory_usage(self.home / "missing"))
        with patch.object(update_ui.shutil, "disk_usage", side_effect=OSError):
            self.assertEqual(update_ui.root_usage(), (None, None))

    def test_download_progress_frames_preserve_terminal_width(self):
        def render(percent, clock, animated):
            line = f" demo.pkg.tar.zst   12.3 MiB   1.2 MiB/s   {clock}  [####--------] {percent:3}%"
            framed = b"\x1b[?25l\r" + line.encode() + b"\r\n"
            styled = update_ui.tint_activity(framed, animated).decode()
            self.assertTrue(styled.startswith("\x1b[?25l\r"))
            clean = update_ui.ANSI.sub("", styled).strip("\r\n")
            self.assertEqual(update_ui.cells(clean), len(line))
            self.assertIn("1.2 MiB/s", clean)
            return clean

        with patch.object(update_ui.time, "monotonic", side_effect=[0, .125]):
            early = render(24, "00:10", True)
            self.assertNotEqual(early, render(24, "00:10", True))
        self.assertIn("ETA 00:10", early)
        self.assertIn("ETA --:--", render(0, "--:--", False))
        self.assertIn("ETA 01:02:03", render(80, "01:02:03", False))
        self.assertGreater(render(80, "00:02", False).count("━"), early.count("━"))
        self.assertNotIn("ETA", render(100, "00:13", True))
        prompt = b"Continue installing? [Y/n] "
        self.assertEqual(update_ui.tint_activity(prompt), prompt)

    def test_completion_keeps_peaks_and_highlights_outcome(self):
        ui = update_ui.Dashboard(True, False)
        ui.event("plan", ["Packages"])
        with patch.object(update_ui, "received", side_effect=[0, 1048576, 1048576]), \
             patch.object(update_ui, "cpu_ticks", side_effect=[(100, 90), (200, 110), (300, 190)]), \
             patch.object(update_ui, "memory_usage", side_effect=[21, 40, 30]), \
             patch.object(update_ui.time, "monotonic", side_effect=[1, 2, 3]):
            for _ in range(3):
                ui.sample()
        self.assertEqual(ui.peaks, {"CPU": 80, "RAM": 40, "RX": 1048576})
        for state, title in [("ok", "Maintenance complete"), ("warn", "Review   Packages"),
                             ("fail", "Failed   Packages")]:
            ui.event("step", ["1"])
            ui.event("result", [state, "3s"])
            with patch.object(ui, "sample"):
                ui.event("summary", ["3s", "1 updated · 1 new", "skipped", "300 MiB",
                                    "not checked", "0", "Packages", state, "3s"])
            for width in [64, 80, 150]:
                rows = ui.lines(width, 20)
                plain = [update_ui.ANSI.sub("", line) for line in rows]
                self.assertTrue(all(update_ui.cells(x) < width for x in plain))
                for text in [title, "RUN STATISTICS", "80%", "40%", "1.0 MiB/s"]:
                    self.assertIn(text, "\n".join(plain))
        ui.event("plan", ["Other"])
        self.assertEqual(ui.peaks, {})

    def test_network_samples_and_layout(self):
        dev = self.home / "dev"
        dev.write_text(" lo: 998 1 2 3\n enp0: 200 5\n wifi: 900 1\n")
        self.assertEqual(update_ui.received(dev), 1100)
        self.assertIsNone(update_ui.received(self.home / "missing"))
        ui = update_ui.Dashboard(True, False)
        ui.event("header", ["yay", "40G", "never"])
        ui.event("plan", ["Step"] * 10)
        ui.event("step", ["3"])
        with patch.object(update_ui, "received", side_effect=[100, 100 + 2**19, 0]), \
                patch.object(update_ui.time, "monotonic", side_effect=[1, 1.5, 2]):
            ui.sample()
            ui.sample()
            self.assertEqual(update_ui.speed(ui.rate), "1.0 MiB/s")
            ui.sample()
            self.assertIsNone(ui.rate)
        with patch.object(ui, "sample"):
            for width, height in [(64, 20), (80, 24), (110, 28), (150, 37)]:
                rows = ui.lines(width, height)
                self.assertLessEqual(len(rows), height - 10)
                for line in rows:
                    self.assertLess(len(re.sub(r"\x1b\[[0-9;]+m", "", line)), width)

    def test_parallel_queries_in_stable_order(self):
        # Each check requires its peers to have started before it can finish.
        barrier = '''
            : > "$HOME/${0##*/}.started"
            for ((i=0; i<100; i++)); do
                if [[ -f $HOME/checkupdates.started && -f $HOME/yay.started && -f $HOME/flatpak.started ]]; then
                    echo "${0##*/}-pkg"
                    exit 0
                fi
                sleep 0.01
            done
            exit 9
        '''
        for tool in ("checkupdates", "yay", "flatpak"):
            self.stub(tool, barrier)
        out, err = self.invoke("update", "--list")
        self.assertEqual(err, b"")
        self.assertNotIn(b"\x1b", out)
        self.assertLess(out.index(b"checkupdates-pkg"), out.index(b"yay-pkg"))
        self.assertLess(out.index(b"yay-pkg"), out.index(b"flatpak-pkg"))

    def test_yay_silent_exit_one_means_no_eligible_upgrades(self):
        self.stub("checkupdates", "exit 2")
        self.stub("flatpak", "exit 0")
        self.stub("yay", "exit 1")
        self.assertEqual(self.invoke("check-updates", "--counts"), (b"0 0 0\n", b""))
        out, err = self.invoke("update", "--list")
        self.assertIn(b"No pending updates", out)
        self.assertEqual(err, b"")

    def test_exit_one_with_output_or_another_helper_is_a_failure(self):
        self.stub("checkupdates", "exit 2")
        self.stub("flatpak", "exit 0")
        for helper, body in [("yay", "echo partial; exit 1"),
                             ("yay", "echo offline >&2; exit 1"),
                             ("paru", "exit 1")]:
            with self.subTest(helper=helper, body=body):
                if helper == "paru":
                    (self.tools / "yay").unlink(missing_ok=True)
                self.stub(helper, body)
                out, err = self.invoke("check-updates", "--counts", status=1)
                self.assertEqual(out, b"0 unknown 0\n")
                self.assertIn(b"AUR update check failed (exit 1)", err)

    def test_partial_results_and_exit_status(self):
        self.stub("checkupdates", "exit 2")
        self.stub("yay", "echo partial; exit 7")
        self.stub("flatpak", "printf 'one\\n\\ntwo\\n'")
        out, err = self.invoke("check-updates", "--counts", status=1)
        self.assertEqual(out, b"0 unknown 2\n")
        self.assertIn(b"AUR update check failed (exit 7)", err)
        out, _ = self.invoke("update", "--list", tty=True, status=1)
        self.assertIn(b"AUR unknown", out)
        self.assertNotIn(b"partial", out)
        self.assertIn(b"\x1b[?25h", out)

    def test_motion_only_during_work(self):
        self.stub("checkupdates", "sleep 0.25; exit 2")
        (self.tools / "yay").unlink()
        (self.tools / "flatpak").unlink()
        out, _ = self.invoke("update", "--list", tty=True)
        self.assertGreaterEqual(out.count(b"Checking Arch"), 2)
        self.assertIn(b"Arch 0", out)
        self.assertIn(b"AUR unavailable", out)
        self.assertIn(b"No pending updates", out)
        for opts, env in [(["--no-animation"], {}), ([], dict(ANIMATIONS="false"))]:
            out, _ = self.invoke("update", "--list", *opts, tty=True, **env)
            self.assertNotIn(b"Checking Arch", out)
            self.assertIn(b"Arch 0", out)

    def test_health_audit_groups_crash_reporters_in_preview(self):
        self.stub("systemctl", """
            [[ $1 == --user ]] && exit 0
            for id in 32 33; do
                echo "drkonqi-coredump-processor@$id-123.service loaded failed failed KDE"
            done
            echo "example.service loaded failed failed Example"
        """)
        out, _ = self.invoke("update", "--full", "--dry-run", "--yes")
        self.assertIn("DrKonqi) · 2".encode(), out)
        self.assertNotIn(b"drkonqi-coredump-processor@", out)
        self.assertIn(b"example.service", out)
        self.assertRegex(out, rb"Health audit +\S+ +WARN")
        self.assertFalse((self.home / ".local/state/update-system").exists())

    def test_full_dry_run(self):
        args = ("update", "--full", "--dry-run", "--yes")
        out, err = self.invoke(*args)
        self.assertEqual(err, b"")
        self.assertNotIn(b"\x1b", out)
        self.assertIn(b"No update steps were applied", out)
        out, _ = self.invoke(*args, tty=True)
        self.assertIn(b"\x1b]9;4;1;100", out)
        self.assertIn(b"\x1b]9;4;0;", out)
        self.assertNotIn(b"\x1b]9;", self.invoke(*args, "--no-animation", tty=True)[0])

    def test_live_output_and_failure_with_simulated_cleanup(self):
        # All commands resolve inside the temporary tools directory. Simulate
        # a failed runtime cleanup, including a progress line with a CR.
        self.stub("sudo", '[[ $1 == -v || $1 == journalctl ]]')
        self.stub("pacman", '[[ $1 == -Qtdq ]]')
        (self.tools / "df").unlink()
        self.stub("df", """
            echo header
            if [[ $1 == -Ph ]]; then echo 'root 1000M 500M 500M'
            elif [[ -e $HOME/cleaning ]]; then echo 'root 1000 372 628'
            else echo 'root 1000 500 500'; : > "$HOME/cleaning"; fi
        """)
        self.stub("flatpak", r"""printf 'starting\rtest runtime 50%%\n'; sleep 0.7; exit 7""")
        (self.tools / "sleep").unlink()
        self.stub("sleep", f'[[ $1 == 50 ]] && set -- 1\nexec {shutil.which("sleep")} "$@"')
        out, _ = self.invoke("update", "--clean", "--yes", tty=True)
        self.assertIn(b"test runtime 50%", out)
        self.assertIn(("█" * 6).encode(), out)
        self.assertIn(b"Reclaimed on /  128 MiB", out)
        self.assertIn(b"Failed to clean unused Flatpak runtimes", out)
        log, = (self.home / ".local/state/update-system").glob("update-*.log")
        self.assertIn(b"test runtime", log.read_bytes())
        self.assertNotIn(b"\x1b[2K", log.read_bytes())


if __name__ == "__main__":
    unittest.main()
