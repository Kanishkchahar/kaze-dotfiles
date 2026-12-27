"""Exercise the custom renderer with Kitty's own cell widths and colors."""
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TabBar(unittest.TestCase):
    def test_window_frame(self):
        command = "import runpy; runpy.run_path('tests/test_tab_bar.py')['TabBar']().check_frame()"
        subprocess.run(["kitty", "+runpy", command], cwd=ROOT, check=True, timeout=15)

    def check_frame(self):
        import os
        import runpy
        import tempfile
        from types import SimpleNamespace
        from unittest.mock import patch

        from kitty import borders, fast_data_types, tab_bar
        from kitty.config import load_config

        config = load_config("kitty/kitty.conf")
        self.assertTrue(config.draw_minimal_borders)
        self.assertFalse(config.draw_window_borders_for_single_window)
        self.assertEqual(config.background_blur, 0)
        if not hasattr(getattr(borders, "Border", None), "radius"):
            return

        bar = SimpleNamespace(draw_func_is_custom=True, is_vertical=False, os_window_id=1,
                              left_edge_is_default=True, right_edge_is_default=True)
        with tempfile.TemporaryDirectory() as directory, \
                patch.dict(os.environ, XDG_CONFIG_HOME=directory, XDG_CURRENT_DESKTOP="KDE"), \
                patch.object(tab_bar, "get_options", return_value=config):
            kwinrc = Path(directory) / "kwinrc"
            # Each reload must replace the hook, never stack another frame.
            for settings, scale, width, height, expected in [
                ("", 1, 874, 189, 24),
                ("Size=16", 1, 1556, 854, 16),
                ("Size=16", 1.5, 874, 189, 24),
                ('Size=16\nAppRules={"kitty":{"radius":12}}', 1, 874, 189, 12),
                ('Size=16\nAppRules={"kitty":{"radius":0}}', 1, 874, 189, 0),
                ("Size=16\nAppRules=bad", 1, 874, 189, 16),
                ("Size=bad", 1, 874, 189, 24),
                ("Size=50", 1, 874, 80, 40),
            ]:
                if settings:
                    kwinrc.write_text("[Round-Corners]\n" + settings)
                with patch.object(fast_data_types, "pt_to_px",
                                  lambda pt, wid: round(pt * 96 / 72 * scale)):
                    runpy.run_path("kitty/tab_bar.py")
                bar.window_geometry = SimpleNamespace(left=27, top=4, right=width-27, bottom=27)
                tabs = SimpleNamespace(left=0, top=4, right=width, bottom=27)
                central = SimpleNamespace(top=30)
                tab_bar.TabBar.update_blank_rects(bar, central, tabs, width, height)
                frames = [rect for rect in bar.blank_rects if rect.radius]
                if expected == 0:
                    self.assertEqual(frames, [])
                    continue
                self.assertEqual(len(frames), 1)
                frame = frames[0]
                self.assertEqual(frame[:4], (0, 0, width, height))
                self.assertEqual((frame.radius, frame.thickness), (expected, 1))
                self.assertEqual(frame.color, borders.BorderColor.active)
                self.assertFalse(frame.render)
                self.assertGreater(len(bar.blank_rects), 1)

    def test_tab_bar(self):
        # Kitty's embedded interpreter provides Screen without opening a window.
        command = "import runpy; runpy.run_path('tests/test_tab_bar.py')['TabBar']().check_tabs()"
        subprocess.run(["kitty", "+runpy", command], cwd=ROOT, check=True, timeout=15)

    def check_tabs(self):
        import runpy
        from types import SimpleNamespace
        from unittest.mock import Mock, patch

        from kitty import tab_bar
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
            renderers = [draw]
            # Exercise the Fedora 0.48 import path even on newer Kitty builds.
            if hasattr(tab_bar, "truncate_line"):
                with patch.dict(vars(tab_bar)):
                    del tab_bar.truncate_line
                    renderers.append(runpy.run_path("kitty/tab_bar.py")["draw_tab"])

        def render(*tabs, width=40):
            screen = Screen(None, 1, 150, 0, 10, 22)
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

        obj.get_cwd_of_active_window.return_value = "/work/kde-rounded-setup"
        self.assertIn("codex · kde-rounded-setup", render(inactive, inactive, active))

        obj.name = "Release"
        self.assertIn("Release", render(active))
        obj.name = "開発" * 30
        alert = active._replace(needs_attention=True)
        for draw in renderers:
            self.assertIn("開発開… ", render(alert, width=14))
            for width in range(1, 32):
                render(inactive, alert, width=width)
