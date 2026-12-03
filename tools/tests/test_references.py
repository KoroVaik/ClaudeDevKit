import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

WEB_KIT = Path(__file__).resolve().parents[2] / "plugins" / "web-kit"
SCRIPT = WEB_KIT / "scripts" / "build-mockups.mjs"
CATALOGUE = WEB_KIT / "catalogue"
GALLERY = WEB_KIT / "gallery"

CATALOGUE_FIELDS = {
    "title": str, "component": str, "source": dict, "picture": str, "fits": list, "notFits": list,
    "implementations": list, "frame": str, "blocks": list,
}
GALLERY_FIELDS = {
    "verdict": str, "component": str, "projectKind": str, "date": str, "why": str, "context": str,
    "frame": str, "blocks": list,
}


def entries(folder):
    if not folder.is_dir():
        return []
    return sorted(folder.glob("*.json"))


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


class ReferenceEntriesTests(unittest.TestCase):
    def check_fields(self, path, entry, fields):
        for name, kind in fields.items():
            self.assertIsInstance(entry.get(name), kind, f"{path.name}: field {name!r} missing or not {kind.__name__}")
        self.assertIn(entry["frame"], ("phone", "desktop"), path.name)
        self.assertTrue(entry["blocks"], f"{path.name}: blocks are empty")

    def test_catalogue_entries_have_their_fields(self):
        # Rule: the designer copies an entry and reads its fit, source and code links; a missing field breaks that
        for path in entries(CATALOGUE):
            entry = load(path)
            self.check_fields(path, entry, CATALOGUE_FIELDS)
            self.assertTrue(entry["source"].get("system") and entry["source"].get("url", "").startswith("https://"), path.name)
            self.assertTrue(entry["picture"].startswith("https://"), path.name)
            self.assertTrue(entry["fits"] and entry["notFits"], path.name)
            for impl in entry["implementations"]:
                for key in ("name", "url", "license"):
                    self.assertIsInstance(impl.get(key), str, f"{path.name}: implementation {key!r}")

    def test_gallery_entries_have_their_fields(self):
        # Rule: a gallery entry carries the owner's verdict and why, which the designer compares a look against
        for path in entries(GALLERY):
            entry = load(path)
            self.check_fields(path, entry, GALLERY_FIELDS)
            self.assertIn(entry["verdict"], ("approved", "rejected"), path.name)

    def test_catalogue_index_lists_every_entry_under_its_component(self):
        # Rule: the designer finds entries through the README index by component type
        readme = (CATALOGUE / "README.md").read_text(encoding="utf-8")
        index = readme.split("## INDEX", 1)[1]
        headings = set(re.findall(r"^### (.+)$", index, re.M))
        linked = set(re.findall(r"\]\(([a-z0-9-]+\.json)\)", index))
        names = {path.name for path in entries(CATALOGUE)}
        self.assertEqual(linked, names, "index links and entry files differ")
        for path in entries(CATALOGUE):
            self.assertIn(load(path)["component"], headings, path.name)

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_every_entry_builds_as_a_mockup(self):
        # Rule: an entry's blocks are copied into a mockup as is, so they must build with the generator
        paths = entries(CATALOGUE) + entries(GALLERY)
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            subprocess.run(["git", "init", "-q"], cwd=project, check=True)
            src = project / "docs" / "mockups" / "src"
            src.mkdir(parents=True)
            for frame in ("phone", "desktop"):
                (project / "docs" / f"mockups-{frame}" / "src").mkdir(parents=True)
            for path in paths:
                entry = load(path)
                screen = {"caption": "Sample", "blocks": entry["blocks"]}
                if entry.get("overlay"):
                    screen["overlay"] = entry["overlay"]
                spec = {"title": path.stem, "frame": entry["frame"], "phones": {"s": screen}, "layout": [[{"phone": "s"}]]}
                name = f"{path.parent.name}-{path.stem}.json"
                (project / "docs" / f"mockups-{entry['frame']}" / "src" / name).write_text(json.dumps(spec), encoding="utf-8")
            for frame in ("phone", "desktop"):
                folder = project / "docs" / f"mockups-{frame}"
                if not any((folder / "src").iterdir()):
                    continue
                result = subprocess.run(
                    ["node", str(SCRIPT), "--dir", str(folder)], cwd=project,
                    capture_output=True, text=True, encoding="utf-8",
                )
                self.assertEqual(result.returncode, 0, result.stderr + result.stdout)


if __name__ == "__main__":
    unittest.main()
