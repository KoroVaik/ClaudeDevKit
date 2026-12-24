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
        self.assertIn('"The talk"', text[start:text.index("\n- ", start)])  # the prompt sends the session to that section
        talk = text[text.index("\n## The talk\n"):text.index("\n## Build in the talk\n")]
        self.assertIn("`dev-kit:question-reader`", talk)
        self.assertIn("plain", talk)

    def test_reader_description_names_discuss(self):
        # Rule: the reader's own description lists «Discuss:» sessions as its callers.
        self.assertIn("«Discuss:» session", READER.read_text(encoding="utf-8").split("---")[1])

    def test_reader_flags_settled_points(self):
        # Rule: the reader gets the approved goal and answers «вже вирішено» for a re-asked settled point.
        text = READER.read_text(encoding="utf-8")
        self.assertIn("approved goal", text.split("---")[1])
        self.assertIn("`N. вже вирішено:", text)

    def test_reader_returns_advice_that_found_nothing_with_no_amount(self):
        # Rule: a reason «не знайдено» goes to the owner only with how much was looked at (retro 2026-12-24).
        text = READER.read_text(encoding="utf-8")
        self.assertIn("«не знайдено»", text)
        self.assertIn("`N. без міри:", text)
        lead = (ROOT / "plugins" / "dev-kit" / "skills" / "project-lead" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("`без міри`", lead[lead.index("The reader check."):lead.index("Reading the owner's answer.")])

    def test_callers_pass_settled_points(self):
        # Rule: the Lead and a «Discuss:» session brief the reader with the settled decisions.
        lead = (ROOT / "plugins" / "dev-kit" / "skills" / "project-lead" / "SKILL.md").read_text(encoding="utf-8")
        check = lead[lead.index("The reader check."):lead.index("Reading the owner's answer.")]
        self.assertIn("approved goal", check)
        self.assertIn("`вже вирішено`", check)
        self.assertIn("already decided", DISCUSS.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
