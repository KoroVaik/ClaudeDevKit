"""UserPromptSubmit hook: a user message that reads like a question but has no «?» (dictation often drops it) reminds
the session to decide whether it asks or states before acting or recording anything.

A message counts when it has no «?» outside pasted text, has at least three words, and opens with a question word
(«чи», «що», «як», «чому», «what», «how», ...) or holds «чи» as a word anywhere. Short answers («так», «ок, роби») and
commands (a leading «/» or «<») never count. Rule: agent-kit's rules, «Answering», the dictated-message bullet. It never
blocks: any error ends it with exit code 0 and no output."""
import json
import re
import sys

PASTED = re.compile(r"<pasted_content\b[^>]*>.*?(</pasted_content>|$)", re.DOTALL)
WORD = re.compile(r"[\w'’-]+", re.UNICODE)
OPENERS = {
    "чи", "що", "шо", "як", "чому", "навіщо", "нащо", "де", "коли", "хто", "який", "яка", "яке", "які", "якого",
    "якої", "яким", "скільки", "куди", "звідки", "хіба", "невже", "може", "можна", "можеш", "можете", "треба",
    "what", "how", "why", "where", "when", "who", "which", "is", "are", "can", "could", "should", "do", "does",
    "did", "will", "would",
}
LEADS = {"а", "і", "й", "то", "так", "ну", "ок", "окей", "and", "so", "but", "ok", "okay"}
ANYWHERE = {"чи"}
NOTE = ("This message may be a dictated question that lost its «?». Before acting or recording a decision, judge from "
        "meaning whether it asks or states; when unsure, ask a reading check (agent-kit's rules, «Answering»).")


def looks_like_question(prompt):
    text = PASTED.sub(" ", str(prompt or "")).strip()
    if not text or text[0] in "/<" or "?" in text:
        return False
    words = [w.lower() for w in WORD.findall(text)]
    if len(words) < 3:
        return False
    if ANYWHERE & set(words):
        return True
    for start in re.split(r"[.!\n]+", text):
        lead = [w.lower() for w in WORD.findall(start)]
        while lead and lead[0] in LEADS:
            lead = lead[1:]
        if lead and lead[0] in OPENERS:
            return True
    return False


def main():
    try:
        call = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        if not looks_like_question(call.get("prompt")):
            return
        sys.stdout.reconfigure(encoding="utf-8")
        json.dump({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": NOTE}},
                  sys.stdout, ensure_ascii=False)
    except Exception:
        return


if __name__ == "__main__":
    main()
    sys.exit(0)
