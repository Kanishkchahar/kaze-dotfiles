"""Offline tests for the Arch updater. Only stubs can act as package managers."""
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

BIN = Path(__file__).resolve().parents[1] / "bin"


class Updater(unittest.TestCase):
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

    def test_health_audit_groups_crash_reporters_and_logs_each_unit(self):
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
        log, = (self.home / ".local/state/update-system").glob("update-*.log")
        self.assertEqual(log.read_text().count("FAILED UNIT: drkonqi-coredump-processor@"), 2)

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
        self.stub("flatpak", r"""printf 'starting\rtest runtime\n'; sleep 0.7; exit 7""")
        (self.tools / "sleep").unlink()
        self.stub("sleep", f'[[ $1 == 50 ]] && set -- 1\nexec {shutil.which("sleep")} "$@"')
        out, _ = self.invoke("update", "--clean", "--yes", tty=True)
        self.assertIn(b"test runtime", out)
        self.assertIn(b"Failed to clean unused Flatpak runtimes", out)
        log, = (self.home / ".local/state/update-system").glob("update-*.log")
        self.assertIn(b"test runtime", log.read_bytes())
        self.assertNotIn(b"\x1b[2K", log.read_bytes())


if __name__ == "__main__":
    unittest.main()
