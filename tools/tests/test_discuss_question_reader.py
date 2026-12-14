import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DISCUSS = ROOT / "plugins" / "dev-kit" / "skills" / "project-lead" / "discuss.md"
READER = ROOT / "plugins" / "dev-kit" / "agents" / "question-reader.md"


class DiscussQuestionReaderTests(unittest.TestCase):
    def test_discuss_first_prompt_runs_reader(self):
        # Rule: a «Discuss:» session checks each new question with the question reader before the owner sees it.
        text = DISCUSS.read_text(encoding="utf-8")
        start = text.index("First prompt:")
        prompt = text[start:text.index("- It ends with", start)]
        self.assertIn("`dev-kit:question-reader`", prompt)
        self.assertIn("plain", prompt)

    def test_reader_description_names_discuss(self):
        # Rule: the reader's own description lists «Discuss:» sessions as its callers.
        self.assertIn("«Discuss:» session", READER.read_text(encoding="utf-8").split("---")[1])


if __name__ == "__main__":
    unittest.main()
