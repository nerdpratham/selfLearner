"""Step 6: measure whether lessons really make the chatbot better.

The same questions are asked twice: once with no lessons and once with
a lesson. Each answer is marked by code, not by a person. Every question is
asked several times, because the model's answers vary from run to run.

Run it with:  python 06_measure.py
"""

import contextlib
import importlib
import io
import re
import urllib.error

step5 = importlib.import_module("05_learning")

REPEATS = 3

# The lesson being tested. (Your real lessons.json is not used here.)
LESSONS = ["Answer with only the answer itself, with no full sentences."]


def is_exactly(expected):
    """Pass if the reply is only the expected answer, ignoring case, commas and punctuation."""

    def check(reply):
        cleaned = re.sub(r"[^\w.]", "", reply).strip(".").lower()
        return cleaned == expected

    return check


def is_a_real_answer(reply):
    """Pass if the reply is a proper explanation (more than a few words)."""
    return len(reply.split()) >= 8


# Questions the lesson should change.
LESSON_TESTS = [
    ("What is the capital of France?", is_exactly("paris")),
    ("What is the capital of Spain?", is_exactly("madrid")),
    ("What is the capital of Germany?", is_exactly("berlin")),
    ("What colour is the sky on a clear day?", is_exactly("blue")),
    ("What is 23 * 19?", is_exactly("437")),
    ("What is 15% of 2400?", is_exactly("360")),
]

# Questions the lesson must NOT damage: these need a real explanation.
SIDE_EFFECT_TESTS = [
    ("Explain in two sentences why the sky is blue.", is_a_real_answer),
    ("Explain in two sentences what an AI agent is.", is_a_real_answer),
]


def score(tests, lessons):
    """Return (passed, asked, failures) for one group of questions."""
    passed = asked = 0
    failures = []
    for question, check in tests:
        for _ in range(REPEATS):
            # Hide the "[using ...]" lines, so only the results are shown.
            with contextlib.redirect_stdout(io.StringIO()):
                reply = step5.reply_to(question, [], lessons, [])
            asked += 1
            if check(reply):
                passed += 1
            else:
                failures.append((question, reply))
    return passed, asked, failures


def main():
    print(f"Each question is asked {REPEATS} times for each setting.\n")
    rows = []
    try:
        for name, tests in [("lesson applies", LESSON_TESTS), ("must stay unchanged", SIDE_EFFECT_TESTS)]:
            before = score(tests, [])
            after = score(tests, LESSONS)
            rows.append((name, before, after))
    except urllib.error.URLError:
        print("Could not reach Ollama. Is it installed and running?")
        return

    print(f"{'group':<22}{'no lessons':>12}{'with lesson':>14}")
    for name, before, after in rows:
        print(f"{name:<22}{before[0]:>8}/{before[1]:<3}{after[0]:>10}/{after[1]:<3}")

    failures = [failure for _, _, after in rows for failure in after[2]]
    if failures:
        print("\nStill wrong with the lesson:")
        for question, reply in failures:
            print(f"  {question}  ->  {reply.strip()[:80]!r}")


if __name__ == "__main__":
    main()
