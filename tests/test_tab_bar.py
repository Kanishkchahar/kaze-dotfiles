"""Exercise the custom renderer with Kitty's own cell widths and colors."""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TabBar(unittest.TestCase):
    def test_tab_bar(self):
        # Kitty's embedded interpreter provides Screen without opening a window.
        command = "import runpy; runpy.run_path('tests/test_tab_bar.py')['TabBar']().check_tabs()"
        subprocess.run(["kitty", "+runpy", command], cwd=ROOT, check=True, timeout=15)

    def check_tabs(self):
        import runpy
        from types import SimpleNamespace
        from unittest.mock import Mock, patch

        from kitty.config import load_config
        from kitty.fast_data_types import Screen
        from kitty.tab_bar import TabBarData

        config = load_config("kitty/kitty.conf")
        self.assertEqual(config.tab_bar_min_tabs, 1)
        data = SimpleNamespace(max_tab_title_length=config.tab_title_max_length)
        obj = Mock()
        obj.name = ""
        obj.get_cwd_of_active_window.return_value = "/work/aurora"
        obj.get_exe_of_active_window.return_value = "zsh"
        process = {"cmdline": ["-zsh"]}
        obj.active_window.child.foreground_processes = [process]
        with patch("kitty.fast_data_types.get_boss") as boss:
            boss.return_value.tab_for_id.return_value = obj
            draw = runpy.run_path("kitty/tab_bar.py")["draw_tab"]

        def render(*tabs, width=40):
            screen = Screen(None, 1, 150, 0, 10, 22, 1)
            for i, tab in enumerate(tabs):
                last = i == len(tabs) - 1
                extra = SimpleNamespace(next_tab=None if last else tabs[i + 1])
                start = screen.cursor.x
                end = draw(data, screen, tab, start, width, i + 1, last, extra)
                self.assertLessEqual(end - start, width)
            line = screen.line(0)
            row = str(line)
            if "" in row:
                separator = line.cursor_from(row.index(""))
                self.assertNotEqual(separator.fg, separator.bg)
            return row

        active = TabBarData("codex", is_active=True)
        inactive = active._replace(is_active=False)
        single = render(active)
        self.assertIn("aurora", single)
        self.assertNotIn("codex", single)
        self.assertNotIn("1 ", single)
        active = active._replace(title="aurora")
        inactive = inactive._replace(title="aurora")
        for cmd in (["codex"], ["node", "/bin/codex.js"]):
            process["cmdline"] = cmd
            row = render(inactive, inactive, active)
            self.assertEqual(row.count("codex · aurora"), 3)
            self.assertIn("1 ", row)
            self.assertIn(" 2 ", row)
            self.assertIn(" 3 ", row)

        obj.name = "Release"
        self.assertIn("Release", render(active))
        obj.name = "開発" * 30
        alert = active._replace(needs_attention=True)
        self.assertIn("… ", render(alert))
        for width in range(1, 32):
            render(inactive, alert, width=width)
