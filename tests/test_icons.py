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

    def test_theme_index(self):
        index = configparser.ConfigParser(interpolation=None)
        index.read(THEME / "index.theme", encoding="utf-8")
        theme = index["Icon Theme"]
        directories = set(theme["Directories"].split(","))
        svg_dirs = {p.parent.relative_to(THEME).as_posix() for p in THEME.rglob("*.svg")}
        self.assertFalse(svg_dirs - directories, "SVG directory missing from theme index")
        self.assertTrue(any(
            (THEME / directory / (theme["Example"] + ".svg")).is_file()
            for directory in directories
        ))
        for directory in directories:
            self.assertTrue((THEME / directory).is_dir())
            self.assertIn(directory, index)
            self.assertEqual(index.getint(directory, "Size"), int(directory.split("x")[0]))

    def test_desktop_folders_and_dolphin_launcher(self):
        index = configparser.ConfigParser(interpolation=None)
        index.read(THEME / "index.theme", encoding="utf-8")
        self.assertLessEqual(index.getint("64x64/places", "MinSize"), 32)
        large = THEME / "64x64"
        folder = (large / "places/folder.svg").read_bytes()
        for name in ("folder-blue", "inode-directory"):
            self.assertEqual((large / "places" / f"{name}.svg").read_bytes(), folder)
        launcher = (large / "apps/org.kde.dolphin.svg").read_bytes()
        self.assertNotEqual(launcher, folder)
        for name in ("dolphin", "dolphin-root", "system-file-manager"):
            self.assertEqual((large / "apps" / f"{name}.svg").read_bytes(), launcher)

    def test_dolphin_folder_color_choices(self):
        places = THEME / "64x64/places"
        colors = ("violet", "green", "cyan", "red", "orange", "yellow")
        icons = [(places / f"folder-{color}.svg").read_bytes() for color in colors]
        self.assertEqual(len(set(icons)), len(colors))
        self.assertEqual(icons[0], (places / "folder.svg").read_bytes())

    def test_dolphin_places(self):
        places = THEME / "64x64/places"
        for name, tint in (("folder", "#c6b6fa"), ("folder-download", "#a6ebcf"),
                           ("folder-documents", "#b2d8ff"), ("folder-pictures", "#ffc0d1")):
            with self.subTest(folder=name):
                self.assertIn(tint, (places / f"{name}.svg").read_text())
        special = ("favorites", "folder-network", "folder-locked", "user-trash", "user-trash-full")
        self.assertEqual(len({(places / f"{name}.svg").read_bytes() for name in special}), len(special))
        self.assertEqual((places / "folder-favorites.svg").read_bytes(), (places / "favorites.svg").read_bytes())
        families = (
            ("download", "downloads"),
            ("documents",),
            ("pictures", "picture", "images", "image"),
            ("videos", "video"),
        )
        for directory, suffix in (
            ("24x24/places", ""), ("24x24/places", "-symbolic"), ("64x64/places", ""),
        ):
            with self.subTest(directory=directory, suffix=suffix):
                designs = set()
                for names in families:
                    files = [THEME / directory / f"folder-{n}{suffix}.svg" for n in names]
                    versions = {file.read_bytes() for file in files}
                    self.assertEqual(len(versions), 1, f"Aliases disagree for {names}")
                    designs.update(versions)
                self.assertEqual(len(designs), len(families))

    def test_launcher_categories(self):
        index = configparser.ConfigParser(interpolation=None)
        index.read(THEME / "index.theme", encoding="utf-8")
        directory = "24x24/categories"
        self.assertIn(directory, index["Icon Theme"]["Directories"].split(","))
        self.assertEqual(index[directory]["Context"], "Categories")
        self.assertEqual(index.getint(directory, "Size"), 24)

        categories = (
            "all", "development", "education", "games", "graphics", "internet",
            "multimedia", "network", "office", "other", "science", "system", "toys", "utilities",
        )
        names = [f"applications-{category}" for category in categories]
        names.append("help-about")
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

    def test_symbolic_outlines(self):
        # GTK recolors the fill of symbolic SVGs and can discard their strokes.
        small = THEME / "24x24"
        for name in ("actions/window-close", "categories/help-about", "categories/x",
                     "categories/office-calendar", "categories/accessories-text-editor"):
            self.assertTrue((small / f"{name}-symbolic.svg").is_file(), name)
        for file in small.rglob("*-symbolic.svg"):
            with self.subTest(icon=file.relative_to(THEME)):
                root = ET.parse(file).getroot()
                paths = root.findall(f".//{SVG}path")
                self.assertTrue(paths)
                for path in paths:
                    self.assertNotIn(path.get("fill", root.get("fill")), (None, "none", "transparent"))
                    self.assertTrue(path.get("d", "").strip().lower().endswith("z"))
