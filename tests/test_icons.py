"""Validate Yoru Line icons without requiring a running Plasma session."""
import configparser
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path


THEME = Path(__file__).resolve().parents[1] / "icons" / "Yoru-Line"
SVG = "{http://www.w3.org/2000/svg}"
HREF = ("href", "{http://www.w3.org/1999/xlink}href")


class IconTheme(unittest.TestCase):
    def test_svg_files(self):
        files = sorted(THEME.rglob("*.svg"))
        self.assertTrue(files)
        for file in files:
            with self.subTest(icon=file.relative_to(THEME)):
                source = file.read_text(encoding="utf-8")
                root = ET.fromstring(source)
                self.assertEqual(root.tag, SVG + "svg")
                self.assertGreater(len(root), 0)
                _, _, width, height = map(float, root.attrib["viewBox"].split())
                self.assertGreater(width, 0)
                self.assertEqual(width, height)

                ids = [node.attrib["id"] for node in root.iter() if "id" in node.attrib]
                self.assertEqual(len(ids), len(set(ids)), "Duplicate SVG IDs")
                refs = set(re.findall(r"url\(#([^)]+)\)", source))
                for node in root.iter():
                    for key, value in node.attrib.items():
                        if key in HREF and value.startswith("#"):
                            refs.add(value[1:])
                self.assertEqual(refs.difference(ids), set())

    def test_launcher_categories(self):
        index = configparser.ConfigParser(interpolation=None)
        index.read(THEME / "index.theme", encoding="utf-8")
        directory = "24x24/categories"
        self.assertIn(directory, index["Icon Theme"]["Directories"].split(","))
        self.assertEqual(index[directory]["Context"], "Categories")
        self.assertEqual(index.getint(directory, "Size"), 24)

        categories = (
            "all", "development", "education", "games", "graphics", "internet",
            "multimedia", "network", "office", "other", "system", "utilities",
        )
        names = [f"applications-{category}" for category in categories]
        names.extend(("help-about", "help-about-symbolic"))
        for name in names:
            with self.subTest(icon=name):
                file = THEME / directory / f"{name}.svg"
                icon = ET.parse(file).getroot()
                self.assertEqual(icon.get("viewBox"), "0 0 24 24")
                # The existing All icon uses white inside its clipping mask.
                strokes = {n.get("stroke") for n in icon.iter() if "stroke" in n.attrib}
                widths = {n.get("stroke-width") for n in icon.iter() if "stroke-width" in n.attrib}
                self.assertEqual(strokes - {"none"}, {"#DDDDDD"})
                self.assertEqual(widths, {"1.2"})
                for node in icon.iter():
                    self.assertIn(node.get("fill"), (None, "none", "white", "#DDDDDD"))

    def test_symbolic_close_button(self):
        # GTK's symbolic renderer can discard strokes. The X needs a filled outline.
        root = ET.parse(THEME / "24x24/actions/window-close-symbolic.svg").getroot()
        paths = root.findall(f".//{SVG}path")
        self.assertTrue(any(
            path.get("fill", root.get("fill", "black")) not in ("none", "transparent")
            and path.get("d", "").strip().lower().endswith("z")
            for path in paths
        ))
