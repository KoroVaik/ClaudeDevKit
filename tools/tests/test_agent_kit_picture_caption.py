import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

SCRIPT = Path(__file__).resolve().parents[2] / "plugins" / "agent-kit" / "hooks" / "picture-caption.py"
SPEC = importlib.util.spec_from_file_location("picture_caption", SCRIPT)
pc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pc)


def run(tool_input, tool_name="SendUserFile"):
    proc = subprocess.run([sys.executable, "-I", "-X", "utf8", str(SCRIPT)],
                          input=json.dumps({"tool_name": tool_name, "tool_input": tool_input}).encode("utf-8"),
                          capture_output=True, timeout=60)
    out = proc.stdout.decode("utf-8")
    return json.loads(out)["hookSpecificOutput"] if out.strip() else None


class PictureCaptionTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)

    def picture(self, name="shot.png", size=(600, 400)):
        path = str(Path(self.dir) / name)
        Image.new("RGB", size, (0, 120, 200)).save(path)
        return path

    def test_non_picture_file_passes_silently(self):
        """Rule: only pictures need a caption."""
        self.assertIsNone(run({"files": [str(Path(self.dir) / "report.pdf")]}))

    def test_picture_without_caption_is_refused(self):
        """Rule: a picture send with no caption is refused (owner's point 2a)."""
        for caption in (None, "", "  ", "<u></u>", "*[]*"):
            ti = {"files": [self.picture()]}
            if caption is not None:
                ti["caption"] = caption
            out = run(ti)
            self.assertEqual("deny", out["permissionDecision"], caption)
            self.assertIn("caption", out["permissionDecisionReason"])

    def test_caption_is_drawn_on_a_copy(self):
        """Flow: the caption is printed in a strip on top; the rest of the input is kept."""
        src = self.picture()
        out = run({"files": [src], "caption": "1. Головна сторінка\n<u>друга</u> лінія", "x": 1}, "mcp__a__SendUserFile")
        new = out["updatedInput"]
        self.assertNotIn("permissionDecision", out)
        self.assertEqual(1, new["x"])
        path = new["files"][0]
        self.assertNotEqual(src, path)
        self.assertEqual("shot.png", Path(path).name)
        self.addCleanup(shutil.rmtree, str(Path(path).parent), True)
        with Image.open(path) as im:
            self.assertEqual("PNG", im.format)
            self.assertEqual(600, im.width)
            self.assertGreater(im.height, 400)

    def test_short_one_line_caption_passes(self):
        """Rule: the caption form of the rules (subject, value, opinion in brackets) is printed."""
        out = run({"files": [self.picture()], "caption": "*[Щипок, деталізація 6,6 мм (складка широка й м'яка)]*"})
        self.assertIn("updatedInput", out)
        self.addCleanup(shutil.rmtree, str(Path(out["updatedInput"]["files"][0]).parent), True)

    def test_italic_form_loses_its_asterisks(self):
        """Rule: `*[...]*` is printed in italic, brackets kept, asterisks taken off; other asterisks are text."""
        for caption, line in (("*[Два комутатори, port 49]*", ("[Два комутатори, port 49]", "italic")),
                              ("*[2. Варіант Б (легше)]*", ("[2. Варіант Б (легше)]", "italic")),
                              ("*[Поле 3 * 4]*", ("[Поле 3 * 4]", "italic")),
                              ("*[Маска *.png (нова)]*", ("[Маска *.png (нова)]", "italic")),
                              ("**Готово**", ("Готово", "title")),
                              ("Поле 3 * 4 * 5", ("Поле 3 * 4 * 5", "title"))):
            self.assertEqual([line], pc.caption_lines(caption))
        self.assertEqual("ariali.ttf", pc.FONT_FILES["italic"])

    def test_underline_marks_and_emoji_are_dropped(self):
        """Edge: emoji and <u> marks render as boxes or raw tags on the picture."""
        self.assertEqual(["1. Готово", "next line"],
                         [t for t, _ in pc.caption_lines("1. <u>Готово</u> ✅️ \U0001F600\n\n next ‍line ")])

    def test_sign_that_would_vanish_is_refused_by_name(self):
        """Rule: a caption never loses a sign silently; the refusal names it, the word passes."""
        for caption, sign in (("1. Кнопка «Підтвердити» і ✕", "✕"), ("1. Готово ✅\ufe0f", "✅"), ("1. Час \u23f1", "\u23f1"),
                              ("1. x\n<u>далі \U0001F600</u>", "\U0001F600")):
            out = run({"files": [self.picture()], "caption": caption})
            self.assertEqual("deny", out["permissionDecision"], caption)
            self.assertIn(f"picture: {sign}. ", out["permissionDecisionReason"])
        for caption in ("1. Кнопка «Підтвердити» і хрестик", "№ 2 → «їжа» - 5 °C, 3 × 4 ≥ 10 грн… ’ґ’"):
            out = run({"files": [self.picture()], "caption": caption})
            self.assertIn("updatedInput", out, caption)
            self.addCleanup(shutil.rmtree, str(Path(out["updatedInput"]["files"][0]).parent), True)

    def test_two_pictures_pass_unchanged(self):
        """Rule: one caption per call, so several pictures are left as they are."""
        self.assertIsNone(run({"files": [self.picture("a.png"), self.picture("b.jpg")], "caption": "1. x"}))

    def test_missing_file_passes_unchanged(self):
        """Edge: a drawing failure never breaks the send."""
        self.assertIsNone(run({"files": [str(Path(self.dir) / "gone.png")], "caption": "1. x"}))


if __name__ == "__main__":
    unittest.main()
